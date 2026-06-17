# Errors & troubleshooting

## HTTP status model

- `2xx` success (usually with a body; **`204` = success, empty body**).
- `4xx` client error — the body explains why.
- `5xx` server error — but see the 415-disguised-as-500 trap below.

## Error body shape

Application errors come back as an RFC-7807-style problem+json:

```json
{ "path": "/v1/prop/competitions/{uuid}/accounts",
  "status": 500,
  "type": "error://broker-api/internal",
  "title": "Internal error.",
  "detail": "Internal application error.",
  "timestamp": "2025-05-19T02:22:24.845Z",
  "additionalInfo": null }
```

Validation errors are plainer, e.g. `400 "Required query parameter 'systemUuid' is not present."`.
`scripts/crm_api.py` parses `title`/`detail`/`type` into `CrmApiError`.

## First discriminator: is the body HTML or JSON?

```
Got an error?
├─ Body is HTML ("<!doctype html> … HTTP Status 500/403 …")
│     → it failed BEFORE the application: WAF / CloudFlare / nginx / load-balancer,
│       or your IP isn't whitelisted, or the host is down.
│       It is NOT your payload or token. Fix: whitelist your egress IP, check the
│       host/env, retry. (CrmApiError.kind == "infrastructure")
└─ Body is JSON
      → application-level. Read `status` + `detail`/`title` and use the tree below.
```

## Decision trees by root cause

### `500 "Internal application error"` on a POST/PUT
Most common cause is **not actually a server bug** — it's a `415 Unsupported Media Type` the gateway
re-wraps as 500, because the request had **no JSON body / wrong `Content-Type`**.
- Send `Content-Type: application/json` and a real JSON body (in cURL: `--data-raw '{...}'`, not a
  form post). The Python client does this automatically.
- Next most common: a **bad reference value** in the body — e.g. a **wrong `groupName`** (must match
  exactly, discover via `GET /v1/group-names?systemUuid=...`) or a non-existent `offerUuid`/`uuid`.
- Only if body + content-type + ids are all correct is it a genuine server-side issue → retry with
  backoff; if it persists, capture `path` + `timestamp` and contact support.

### `401 Unauthorized`
- Missing/!`Bearer` header, wrong token, or **token revoked**. Verify the header is
  `Authorization: Bearer <apiKey>` (verified correct on UAT).
- **Env mismatch**: sandbox key on a prod URL or vice-versa (the classic "Invalid apiToken value"
  pattern is live-creds-on-test). Match key ↔ base URL.

### `403 Forbidden` / "permission denied"
- The token is valid but its **CRM user lacks the API ACCESS right** for this endpoint (e.g.
  confirming payments, deleting offers, creating OTT, Prediction Market). Grant the right in
  CRM Back Office → API Access.
- Or the call touches **groups/logins outside the key's scope** → widen the scope or target only
  in-scope accounts.

### `400 Bad request`
- A required **query param is missing or sent empty** (e.g. `systemUuid` on `group-names`). Don't
  send `""`/`null` — omit the key. Verify required params in `endpoints.md`.
- Malformed value: bad UUID (36 chars, hyphens), non-RFC-3339 date (`T`…`Z`), or an invalid enum
  (case-sensitive).

### `404 Not Found`
- Expected for "no data yet" on some prop reads (`account-targets`, `failure-snapshot`).
- Otherwise a wrong id or wrong path/version (`v1` vs `v2`).

### `429 Too Many Requests`
- You exceeded 500/min (or 200/min on bulk endpoints, or a lower per-broker cap). Back off
  (honour `Retry-After`); the client retries automatically. For continuous monitoring switch from
  REST polling to **gRPC streams**.

### Payments not booking / stuck
- `FAILED` vs `FAILED_PAYMENT`: broker-side vs PSP-side (see `payments.md`).
- "Payment request operation not allowed" / access-denied in processing logs → the key/user lacks
  the payments right, or the gateway/account currency don't match. Use a `MANUAL` gateway whose
  currency equals the trading-account currency.

### gRPC stream errors
See `grpc-streaming.md` for the full table. Quick map: `UNAUTHENTICATED` = token; `PERMISSION_DENIED`
= scope/right; `INVALID_ARGUMENT` = bad id/group; `RESOURCE_EXHAUSTED` = too many open streams
(close gracefully, then retry); `UNAVAILABLE` = transient (backoff); `UNKNOWN` = stub mismatch.

## Quick self-check before opening a ticket

1. Base URL matches the token's environment? (sandbox ↔ sandbox key)
2. `Authorization: Bearer <apiKey>` present? Token not revoked?
3. JSON body + `Content-Type: application/json` on writes?
4. IDs valid and in-scope (`offerUuid`, `systemUuid`, `groupName`, `login`)?
5. Required params present, empties omitted, dates RFC-3339-Z, enums exact-case?
6. Is the error body HTML (infra/IP) or JSON (app)?
7. Reproduce with `python scripts/smoke_test.py` (proves auth + connectivity).
