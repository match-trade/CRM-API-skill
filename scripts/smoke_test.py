#!/usr/bin/env python3
"""
Connectivity + auth smoke test for the Match-Trader CRM-API.

Hits the simplest no-parameter GET endpoints (offers / payment-gateways / branches /
roles). A 200 proves: DNS + TLS + your IP isn't WAF-blocked + the token is valid +
the token's CRM role has read access. Defaults to the SANDBOX and the token in
.local.md. Production is only used if you explicitly pass --base-url.

It also tries both auth schemes ("Bearer <token>" and the raw token) and tells you
which one the server accepts, and extracts systemUuid / branchUuid / offerUuid from
/v1/offers so you have the IDs you need for the next calls.

    python smoke_test.py
    python smoke_test.py --base-url https://crm-api-demo.match-trader.com
"""
from __future__ import annotations

import argparse
import sys

from crm_api import CrmApiClient, CrmApiError, SANDBOX_BASE_URL

# Collection endpoints don't share one envelope: some wrap the list in a named key
# (offers/paymentGateways/branches/roles), the paginated ones use Spring's "content".
_LIST_KEYS = ("content", "offers", "paymentGateways", "branches", "roles", "timelineEvents")


def extract_list(resp):
    if isinstance(resp, list):
        return resp
    if isinstance(resp, dict):
        for k in _LIST_KEYS:
            if isinstance(resp.get(k), list):
                return resp[k]
    return None


def try_scheme(base_url, scheme):
    c = CrmApiClient(base_url=base_url, auth_scheme=scheme, max_retries=0)
    # bypass the auto-fallback so we learn which scheme genuinely works
    return c.request("GET", "v1/offers", _auth_scheme=scheme)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default=SANDBOX_BASE_URL)
    args = ap.parse_args(argv)

    print(f"== CRM-API smoke test ==\nbase_url: {args.base_url}")
    if args.base_url != SANDBOX_BASE_URL:
        print("!! non-sandbox base URL -- this may be PRODUCTION. Ctrl-C now if unintended.")

    working_scheme = None
    offers = None
    for scheme in ("bearer", "raw"):
        try:
            offers = try_scheme(args.base_url, scheme)
            working_scheme = scheme
            print(f"[OK] auth scheme '{scheme}' accepted -> GET v1/offers 200")
            break
        except CrmApiError as e:
            print(f"[--] auth scheme '{scheme}': {e}")

    if working_scheme is None:
        print("\nFAILED: neither auth scheme worked. Check token, IP whitelist, and base URL.")
        return 1

    items = extract_list(offers)
    if items:
        print(f"\noffers returned: {len(items)}")
        o = items[0]
        sys_uuid = (o.get("system") or {}).get("uuid")
        branch_uuid = (o.get("branch") or {}).get("uuid")
        print("  first offer:")
        print(f"    offerUuid   = {o.get('uuid')}")
        print(f"    name        = {o.get('name')}  (demo={o.get('demo')}, currency={o.get('currency')})")
        print(f"    groupName   = {o.get('groupName')}")
        print(f"    systemUuid  = {sys_uuid}")
        print(f"    branchUuid  = {branch_uuid}")
    else:
        print("\n(no offers visible to this token yet -- connectivity still proven)")

    c = CrmApiClient(base_url=args.base_url, auth_scheme=working_scheme)
    for path in ("v1/payment-gateways", "v1/branches", "v1/roles"):
        try:
            r = c.get(path)
            lst = extract_list(r)
            n = len(lst) if lst is not None else "?"
            print(f"[OK] GET {path} -> {n} item(s)")
        except CrmApiError as e:
            print(f"[!!] GET {path}: {e}")

    print(f"\nPASS. Use auth_scheme='{working_scheme}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
