# Code examples — cURL / Node.js / PHP

Python lives in `scripts/crm_api.py` (`CrmApiClient`). Below are the same calls in cURL, Node.js
and PHP. In every language: send `Authorization: Bearer <apiKey>` and, on writes,
`Content-Type: application/json` with a **raw JSON** body (a non-JSON content-type is the #1 cause
of a spurious `415`→`500`). Default base URL = sandbox `https://crm-api-demo.match-trader.com`.

## cURL

```bash
BASE="https://crm-api-demo.match-trader.com"
KEY="YOUR_API_KEY"

# Smoke test / list offers (no params required)
curl -s "$BASE/v1/offers" -H "Authorization: Bearer $KEY" -H "Accept: application/json"

# Create account (+ trading account, because offerUuid is present)
curl -s -X POST "$BASE/v1/accounts" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  --data-raw '{"email":"jane@example.com","password":"abcd1234",
    "offerUuid":"<offerUuid>","personalDetails":{"firstname":"Jane","lastname":"Doe"}}'

# Manual deposit
curl -s -X POST "$BASE/v1/deposits/manual" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  --data-raw '{"systemUuid":"<systemUuid>","login":"<login>",
    "paymentGatewayUuid":"<gatewayUuid>","amount":150,"comment":"test deposit"}'

# Open a position
curl -s -X POST "$BASE/v1/trading-accounts/positions/open" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  --data-raw '{"systemUuid":"<systemUuid>","login":"<login>",
    "instrument":"EURUSD","orderSide":"BUY","volume":0.10}'

# One-Time-Token (needs the OTT right + whitelisted IP)
curl -s -X POST "$BASE/v1/one-time-token" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  --data-raw '{"email":"jane@example.com","validityTime":30}'
```

## Node.js (built-in fetch, Node 18+)

```js
const BASE = "https://crm-api-demo.match-trader.com";
const KEY  = process.env.CRM_API_TOKEN;

async function call(method, path, body) {
  const res = await fetch(`${BASE}/${path}`, {
    method,
    headers: {
      "Authorization": `Bearer ${KEY}`,
      "Accept": "application/json",
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  if (!res.ok) {
    // HTML body => infra/WAF/IP (not your payload); JSON body => application error
    const isHtml = text.trimStart().startsWith("<");
    throw new Error(`HTTP ${res.status} [${isHtml ? "infrastructure" : "application"}]: ${text.slice(0, 300)}`);
  }
  return res.status === 204 || !text ? null : JSON.parse(text);
}

// examples
const offers = await call("GET", "v1/offers");
await call("POST", "v1/deposits/manual", {
  systemUuid: "<systemUuid>", login: "<login>",
  paymentGatewayUuid: "<gatewayUuid>", amount: 150, comment: "test deposit",
});
```

## PHP (cURL)

```php
<?php
$BASE = "https://crm-api-demo.match-trader.com";
$KEY  = getenv("CRM_API_TOKEN");

function crm_call($method, $path, $body = null) {
    global $BASE, $KEY;
    $ch = curl_init("$BASE/$path");
    $headers = ["Authorization: Bearer $KEY", "Accept: application/json"];
    curl_setopt($ch, CURLOPT_CUSTOMREQUEST, $method);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    if ($body !== null) {
        $headers[] = "Content-Type: application/json";
        curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($body));
    }
    curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
    $resp = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    if ($code < 200 || $code >= 300) {
        $kind = (strlen($resp) && $resp[0] === '<') ? "infrastructure" : "application";
        throw new Exception("HTTP $code [$kind]: " . substr($resp, 0, 300));
    }
    return ($code === 204 || $resp === "") ? null : json_decode($resp, true);
}

$offers = crm_call("GET", "v1/offers");
crm_call("POST", "v1/deposits/manual", [
    "systemUuid" => "<systemUuid>", "login" => "<login>",
    "paymentGatewayUuid" => "<gatewayUuid>", "amount" => 150, "comment" => "test deposit",
]);
```

> All three mirror `scripts/crm_api.py`: Bearer auth, JSON content-type on writes, treat `204` as
> success, and distinguish HTML (infra) from JSON (application) error bodies.

## Node.js / TypeScript — full client (resilience parity with `crm_api.py`)

The snippet above is a minimal fetch wrapper. If you're building anything beyond a one-off script
(e.g. a reporting/dashboard integration), port the resilience behaviour `crm_api.py` already has —
none of it is optional in practice, it's what the Python client had to learn from live 401/429/5xx
responses:

- retry once without the `Bearer ` prefix if a request comes back `401`/`403` (and vice versa) —
  the docs are inconsistent about the scheme, so a hard-coded prefix will eventually get rejected;
- treat an HTML error body as infrastructure (WAF/CloudFlare/nginx, not your request) and a JSON
  body as an application error — don't try to `JSON.parse` an HTML `500` page;
- back off and retry on `429` and `5xx` (`Retry-After` header if present, exponential otherwise);
- treat `204` as success with no body.

```ts
type AuthScheme = "bearer" | "raw";

export class CrmApiError extends Error {
  constructor(
    public status: number,
    public kind: "application" | "infrastructure" | "transport",
    public body: string,
    public path: string,
    public title?: string,
    public detail?: string,
    public type?: string,
  ) {
    super(`HTTP ${status} [${kind}] on ${path}${title || detail ? `: ${title ?? ""} ${detail ?? ""}`.trim() : ""}`);
  }
}

export class CrmApiClient {
  constructor(
    private baseUrl = process.env.CRM_API_BASE_URL ?? "https://crm-api-demo.match-trader.com",
    private token = process.env.CRM_API_TOKEN!,
    private authScheme: AuthScheme = (process.env.CRM_API_AUTH_SCHEME as AuthScheme) ?? "bearer",
    private maxRetries = 2,
  ) {
    if (!this.token) throw new Error("Set CRM_API_TOKEN (CRM Back Office -> API Access).");
  }

  private authValue(scheme: AuthScheme = this.authScheme) {
    if (this.token.toLowerCase().startsWith("bearer ")) return this.token; // already prefixed
    return scheme === "bearer" ? `Bearer ${this.token}` : this.token;
  }

  private toError(status: number, raw: string, path: string): CrmApiError {
    const low = raw.toLowerCase().trimStart();
    if (low.startsWith("<!doctype html") || low.startsWith("<html")) {
      // nginx/WAF/CF page -> infrastructure, not your request
      return new CrmApiError(status, "infrastructure", raw, path);
    }
    let title, detail, type;
    try {
      const j = JSON.parse(raw);
      title = j.title;
      detail = j.detail ?? j.errorMessage ?? j.message;
      type = j.type;
    } catch { /* not JSON either; leave title/detail/type undefined */ }
    return new CrmApiError(status, "application", raw, path, title, detail, type);
  }

  async request(
    method: string,
    path: string,
    { params, body, headers, _authScheme, _attempt = 0 }:
      { params?: Record<string, string | number | undefined>; body?: unknown; headers?: Record<string, string>; _authScheme?: AuthScheme; _attempt?: number } = {},
  ): Promise<unknown> {
    const url = new URL(`${this.baseUrl}/${path.replace(/^\//, "")}`);
    for (const [k, v] of Object.entries(params ?? {})) {
      if (v !== undefined && v !== "") url.searchParams.set(k, String(v));
    }

    const reqHeaders: Record<string, string> = {
      Accept: "application/json",
      Authorization: this.authValue(_authScheme),
      ...headers,
    };
    let data: string | undefined;
    if (body !== undefined) {
      // A non-JSON content-type is the #1 cause of a spurious 415 the gateway re-wraps as a 500.
      reqHeaders["Content-Type"] = "application/json";
      data = JSON.stringify(body);
    }

    const res = await fetch(url, { method, headers: reqHeaders, body: data });
    if (res.status === 204) return null;
    const raw = await res.text();

    if (res.ok) return raw ? JSON.parse(raw) : null;

    // Auto-fallback once: if Bearer was rejected at the auth layer, retry with the other scheme.
    if ((res.status === 401 || res.status === 403) && !_authScheme && !raw.toLowerCase().slice(0, 200).includes("html")) {
      const alt: AuthScheme = this.authScheme === "bearer" ? "raw" : "bearer";
      try {
        return await this.request(method, path, { params, body, headers, _authScheme: alt });
      } catch { /* fall through to the original-style error below */ }
    }

    // Retry transient 429/5xx with backoff.
    if ((res.status === 429 || res.status >= 500) && _attempt < this.maxRetries) {
      const retryAfter = res.headers.get("Retry-After");
      const delayMs = 1000 * (retryAfter && /^\d+$/.test(retryAfter) ? Number(retryAfter) : 2 ** (_attempt + 1));
      await new Promise((r) => setTimeout(r, delayMs));
      return this.request(method, path, { params, body, headers, _authScheme, _attempt: _attempt + 1 });
    }

    throw this.toError(res.status, raw, path);
  }

  get(path: string, params?: Record<string, string | number | undefined>) {
    return this.request("GET", path, { params });
  }
  post(path: string, body?: unknown, params?: Record<string, string | number | undefined>) {
    return this.request("POST", path, { params, body });
  }

  /** Walk a Spring page envelope ({content, totalPages, number, ...}) and flatten `content`. */
  async *iterItems(path: string, params: Record<string, string | number | undefined> = {}, pageSize = 100) {
    let page = 0;
    while (true) {
      const resp: any = await this.get(path, { ...params, page, size: pageSize });
      if (!resp || !Array.isArray(resp.content)) {
        if (Array.isArray(resp)) yield* resp;
        return;
      }
      yield* resp.content;
      page += 1;
      if (resp.totalPages == null || page >= resp.totalPages || resp.content.length === 0) return;
    }
  }
}
```

This mirrors `crm_api.py` feature-for-feature (auth fallback, HTML-vs-JSON discrimination, 429/5xx
backoff, page-envelope iteration) so Node/TypeScript integrators aren't working from a materially
weaker reference than Python ones.
