# Authentication

## The token

- Authentication is **token-based**. Put the token in the `Authorization` header on **every**
  REST request; for gRPC, pass the same value as the `authorization` **metadata** key.
- The token is your **CRM API key**. It is generated and managed in **CRM Back Office → API Access**
  (or issued by Match-Trade IT-Support). It is tied to a specific **CRM user account** and
  **inherits that user's role and permissions** — an API key created for an Admin user has Admin
  rights; a scoped user's key is limited to its branch/group scope and per-endpoint rights.
- Tokens are **valid until revoked** (no expiry). The sandbox demo key is permanent.
- **Don't confuse it with backend Token + HMAC.** The token/HMAC pairs generated in the backend
  Admin panel (Special Accounts) sign in to the Admin and Manager applications only — they are
  **not** valid for CRM-API requests. Only the CRM API key works here.
- Always use TLS (port 443). Plain HTTP / insecure connections may be rejected.

## REST header — `Bearer` (verified)

```
Authorization: Bearer <apiKey>
Content-Type: application/json        # required whenever you send a body
Accept: application/json
```

> **Note on the `Authorization` header.** The Authentication page specifies `Authorization: Bearer <token>`,
> but several cURL samples in the docs show `Authorization: {APIKey}` with **no** `Bearer` prefix.
> **Confirmed against the UAT environment (`GET /v1/offers` → `200`): the `Bearer ` prefix is correct** — use it.
> `scripts/crm_api.py` sends `Bearer` by default and, if it ever gets a `401/403` with a JSON
> (application) body, automatically retries once **without** the prefix — so you're covered either way.

## gRPC metadata

```python
metadata = [("authorization", "Bearer <apiKey>")]
stub.SomeRpc(request, metadata=metadata)
```

Use a **secure** channel for public hosts (`grpc.ssl_channel_credentials()`); insecure channels
are only for internal/private hosts. Default gRPC port is **8083**. See `grpc-streaming.md`.

## Permissions / API ACCESS rights

The key carries the CRM user's role plus **per-feature API ACCESS rights** configured in
CRM Back Office. Common gotchas:

- A read/write call returning **`403` / "permission denied"** usually means the key's CRM user
  lacks the right for that endpoint (e.g. confirming payments, deleting offers) — not a bad token.
  Check API ACCESS rights for that user.
- **Group scope**: a key can be scoped to specific groups. Requests touching groups/logins outside
  its scope are rejected. A key with no scope may see all of a partner's groups.
- **Prediction Market** and **One-Time-Token (OTT/SSO)** each require a *dedicated* API permission
  to be enabled on the key.

## One-Time-Token (SSO) — extra requirement

`POST /v1/one-time-token` (log a user into the platform without their password) is protected on
**two** levels:

1. The API key must have the **"Create One-Time Token for Login"** right (API ACCESS).
2. The **caller IP must be whitelisted** (otherwise the WAF blocks it before the app — you get an
   HTML body / connection error, not a JSON 401).

Details and flow: `references/webhooks-and-events.md` (SSO section).

## Credential hygiene

- Keep the key secret. Put it in `.local.md` (gitignored) or env var `CRM_API_TOKEN` — never commit it.
- Use **sandbox** keys against the sandbox base URL and **production** keys against production.
  Mixing them is a frequent cause of auth errors (the analogous Match2Pay "Invalid apiToken value"
  is almost always live-creds-on-test or vice-versa).
