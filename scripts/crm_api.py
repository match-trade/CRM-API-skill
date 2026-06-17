#!/usr/bin/env python3
"""
Match-Trader CRM-API client (stdlib only).

A thin, dependency-free REST client for the Match-Trade CRM-API that bakes in the
common integration pitfalls it handles:

  * always sends `Content-Type: application/json` on bodies  (a missing/!json
    content-type makes the gateway answer 415 -> surfaced as a 500 "Internal error")
  * `Authorization: Bearer <token>` by default, with a no-prefix fallback
    (the docs are inconsistent: the auth page uses "Bearer", some cURL samples don't)
  * parses the RFC-7807 problem+json error envelope the API returns
  * distinguishes an HTML error body (infra/WAF/nginx, NOT your request) from a
    JSON error body (application-level: bad token, missing permission, bad field)
  * understands the Spring page envelope (content/totalPages/totalElements/number/size)
  * 204 No Content is a success (credit in/out, change-password, change-leverage)
  * optional retry with backoff on 429 (rate limit) and 5xx/UNAVAILABLE

Config resolution order (first hit wins):
  1. explicit args to CrmApiClient(...)
  2. environment: CRM_API_BASE_URL, CRM_API_TOKEN, CRM_API_SYSTEM_UUID, CRM_API_AUTH_SCHEME
  3. a .local.md file next to the skill (key: value lines) -- never commit it

Usage:
    from crm_api import CrmApiClient
    c = CrmApiClient()                       # defaults to the sandbox + .local.md token
    offers = c.get("v1/offers")              # smoke-test endpoint, no params required
    acc = c.post("v1/accounts", body={...})  # create account
    for page in c.paginate("v1/deposits", params={"size": 50}):
        ...

CLI:
    python crm_api.py GET  v1/offers
    python crm_api.py GET  v1/deposits --query size=50 sort=created,desc
    python crm_api.py POST v1/deposits/manual --body '{"systemUuid":"...","login":"...","paymentGatewayUuid":"...","amount":150}'
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# The shared, integrator-facing sandbox. partnerID is fixed to 0 here and test
# data is SHARED across everyone -- never push sensitive data, and filter results
# down to the accounts/logins you created.
SANDBOX_BASE_URL = "https://crm-api-demo.match-trader.com"

# Standard limit is 500 req/min; bulk/resource-intensive endpoints 200 req/min.
DEFAULT_TIMEOUT = 30


class CrmApiError(Exception):
    """Raised for any non-2xx response.

    Attributes:
        status        HTTP status code (int)
        kind          'application' (JSON body) | 'infrastructure' (HTML body) | 'transport'
        title/detail  parsed from the problem+json envelope when present
        type          e.g. 'error://broker-api/internal'
        body          raw response text
        path          request path that failed
    """

    def __init__(self, status, kind, body, path, title=None, detail=None, type_=None):
        self.status = status
        self.kind = kind
        self.body = body
        self.path = path
        self.title = title
        self.detail = detail
        self.type = type_
        msg = f"HTTP {status} [{kind}] on {path}"
        if title or detail:
            msg += f": {title or ''} {detail or ''}".rstrip()
        if kind == "infrastructure":
            msg += "  (HTML body -> blocked/erroring BEFORE the app: WAF/CloudFlare/nginx/IP not whitelisted, not your payload)"
        super().__init__(msg)


def _load_local_md(path):
    """Parse simple `key: value` lines out of a .local.md credentials file."""
    cfg = {}
    if not path or not os.path.exists(path):
        return cfg
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("<"):
                continue
            if ":" in line:
                k, _, v = line.partition(":")
                cfg[k.strip().lower().replace(" ", "_")] = v.strip().strip("`").strip()
    return cfg


class CrmApiClient:
    def __init__(
        self,
        base_url=None,
        token=None,
        system_uuid=None,
        auth_scheme=None,          # 'bearer' (default) or 'raw'
        local_md=None,
        timeout=DEFAULT_TIMEOUT,
        max_retries=2,             # retries on 429 / 5xx / transient
        throttle_per_min=None,     # e.g. 200 to stay under the bulk limit
    ):
        env = os.environ
        here = os.path.dirname(os.path.abspath(__file__))
        local_md = local_md or os.path.join(os.path.dirname(here), ".local.md")
        cfg = _load_local_md(local_md)

        self.base_url = (
            base_url or env.get("CRM_API_BASE_URL") or cfg.get("baseurl") or cfg.get("base_url") or SANDBOX_BASE_URL
        ).rstrip("/")
        self.token = token or env.get("CRM_API_TOKEN") or cfg.get("apikey") or cfg.get("token")
        self.system_uuid = (
            system_uuid or env.get("CRM_API_SYSTEM_UUID") or cfg.get("systemuuid") or cfg.get("system_uuid")
        )
        self.auth_scheme = (auth_scheme or env.get("CRM_API_AUTH_SCHEME") or "bearer").lower()
        self.timeout = timeout
        self.max_retries = max_retries
        self._min_interval = (60.0 / throttle_per_min) if throttle_per_min else 0.0
        self._last_call = 0.0

        if not self.token:
            raise ValueError(
                "No API token. Set CRM_API_TOKEN, pass token=..., or add `apiKey:` to .local.md. "
                "The token is your CRM API key (CRM Back Office -> API Access); it inherits that CRM "
                "user's role/permissions."
            )

    # ---- header helpers -------------------------------------------------
    def _auth_value(self, scheme=None):
        scheme = (scheme or self.auth_scheme).lower()
        tok = self.token
        if tok.lower().startswith("bearer "):      # already prefixed
            return tok
        return f"Bearer {tok}" if scheme == "bearer" else tok

    def _normalize_path(self, path):
        # accept 'v1/offers', '/v1/offers', or a full URL
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return f"{self.base_url}/{path.lstrip('/')}"

    # ---- core request ---------------------------------------------------
    def request(self, method, path, params=None, body=None, headers=None, _auth_scheme=None):
        url = self._normalize_path(path)
        if params:
            # drop None/"" so we never send empty filters that some endpoints choke on
            clean = {k: v for k, v in params.items() if v is not None and v != ""}
            if clean:
                url += "?" + urllib.parse.urlencode(clean, doseq=True)

        data = None
        req_headers = {
            "Accept": "application/json",
            "Authorization": self._auth_value(_auth_scheme),
        }
        if body is not None:
            # ALWAYS json. A non-json content-type is the #1 cause of a spurious
            # 415 that the gateway re-wraps as 500 "Internal application error".
            data = json.dumps(body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"
        if headers:
            req_headers.update(headers)

        attempt = 0
        while True:
            self._throttle()
            req = urllib.request.Request(url, data=data, method=method.upper(), headers=req_headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw = resp.read().decode("utf-8", "replace")
                    if resp.status == 204 or not raw.strip():
                        return None
                    ctype = resp.headers.get("Content-Type", "")
                    return json.loads(raw) if "json" in ctype or raw.lstrip()[:1] in "{[" else raw
            except urllib.error.HTTPError as e:
                raw = e.read().decode("utf-8", "replace") if e.fp else ""
                status = e.code
                # Auto-fallback once: if Bearer was rejected at the auth layer, retry raw (and vice-versa).
                if status in (401, 403) and _auth_scheme is None and "html" not in raw.lower()[:200]:
                    alt = "raw" if self.auth_scheme == "bearer" else "bearer"
                    try:
                        return self.request(method, path, params=params, body=body,
                                            headers=headers, _auth_scheme=alt)
                    except CrmApiError:
                        pass  # fall through and raise the original-style error below
                # Retry transient 429/5xx with backoff.
                if status == 429 or 500 <= status < 600:
                    if attempt < self.max_retries:
                        attempt += 1
                        retry_after = e.headers.get("Retry-After")
                        delay = float(retry_after) if (retry_after and retry_after.isdigit()) else (2 ** attempt)
                        time.sleep(delay)
                        continue
                raise self._to_error(status, raw, path)
            except urllib.error.URLError as e:
                if attempt < self.max_retries:
                    attempt += 1
                    time.sleep(2 ** attempt)
                    continue
                raise CrmApiError(0, "transport", str(e.reason), path)

    def _to_error(self, status, raw, path):
        low = raw.lower().lstrip()
        if low.startswith("<!doctype html") or low.startswith("<html"):
            # nginx/WAF/CF page -> infrastructure, not your request
            return CrmApiError(status, "infrastructure", raw, path)
        title = detail = type_ = None
        try:
            j = json.loads(raw)
            if isinstance(j, dict):
                title = j.get("title")
                detail = j.get("detail") or j.get("errorMessage") or j.get("message")
                type_ = j.get("type")
        except Exception:
            pass
        return CrmApiError(status, "application", raw, path, title, detail, type_)

    def _throttle(self):
        if self._min_interval:
            wait = self._min_interval - (time.time() - self._last_call)
            if wait > 0:
                time.sleep(wait)
        self._last_call = time.time()

    # ---- verbs ----------------------------------------------------------
    def get(self, path, params=None, headers=None):
        return self.request("GET", path, params=params, headers=headers)

    def post(self, path, body=None, params=None, headers=None):
        return self.request("POST", path, params=params, body=body, headers=headers)

    def patch(self, path, body=None, params=None, headers=None):
        return self.request("PATCH", path, params=params, body=body, headers=headers)

    def put(self, path, body=None, params=None, headers=None):
        return self.request("PUT", path, params=params, body=body, headers=headers)

    def delete(self, path, params=None, body=None, headers=None):
        return self.request("DELETE", path, params=params, body=body, headers=headers)

    # ---- pagination (Spring page envelope) ------------------------------
    def paginate(self, path, params=None, page_size=100, max_pages=1000):
        """Yield each page dict for endpoints that return {content, totalPages, number,...}.

        Works for GET list endpoints (deposits, withdrawals, accounts, ...). Sends
        page/size and walks until the last page.
        """
        params = dict(params or {})
        params.setdefault("size", page_size)
        page = params.get("page", 0)
        seen = 0
        while seen < max_pages:
            params["page"] = page
            resp = self.get(path, params=params)
            if not isinstance(resp, dict) or "content" not in resp:
                yield resp
                return
            yield resp
            total = resp.get("totalPages")
            page += 1
            seen += 1
            if total is None or page >= total or not resp.get("content"):
                return

    def iter_items(self, path, params=None, page_size=100):
        """Flatten paginate() down to individual `content` items."""
        for pg in self.paginate(path, params=params, page_size=page_size):
            if isinstance(pg, dict) and isinstance(pg.get("content"), list):
                yield from pg["content"]
            elif isinstance(pg, list):
                yield from pg


# ---- CLI ----------------------------------------------------------------
def _main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    method, path = argv[0], argv[1]
    params, body = {}, None
    i = 2
    while i < len(argv):
        if argv[i] == "--query":
            i += 1
            while i < len(argv) and not argv[i].startswith("--"):
                k, _, v = argv[i].partition("=")
                params[k] = v
                i += 1
        elif argv[i] == "--body":
            body = json.loads(argv[i + 1])
            i += 2
        else:
            i += 1
    client = CrmApiClient()
    try:
        out = client.request(method, path, params=params or None, body=body)
        print(json.dumps(out, indent=2, ensure_ascii=False) if out is not None else "(204 No Content - success)")
        return 0
    except CrmApiError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        print(f"  kind={e.kind} status={e.status} type={e.type}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
