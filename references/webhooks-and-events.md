# CRM events — webhooks, streams & SSO

CRM events (payment events + timeline events) are delivered two ways; pick per integration:

1. **Webhooks** — HTTP POST to your receiver. Good for low/medium volume and simple stacks.
2. **gRPC streams** — long-lived, low-latency. Good for high volume / real-time. See `grpc-streaming.md`.

## Webhooks

- **Setup is via Match-Trade support**, not self-service: you provide the receiver URL and the set
  of **account UUIDs or branch UUIDs** to subscribe.
- Delivery: HTTP **POST**, JSON body. Your endpoint should return a **2xx** quickly and do the work
  asynchronously.
- The public docs don't specify a signature/HMAC, retry policy, or dedup guarantees — so **build
  defensively**:
  - **Be idempotent.** Key on the event's stable id (e.g. transaction `uuid`/`paymentId`) so a
    redelivery doesn't double-book. (`assets/webhook_handler.py` shows this.)
  - Don't assume ordering; reconcile against REST if order matters.
  - If you need delivery guarantees/secret verification, confirm specifics with support when the
    webhook is provisioned.

### Event types (timeline)

`VOIP_CALL, NOTE, TASK_CALL, TASK, LEAD_ASSIGNMENT, FAILED_DEPOSIT, SUCCESSFUL_DEPOSIT,
WITHDRAWAL_TO_CONFIRM, STOP_LOSS, TAKE_PROFIT, ORDER_ACTIVATION, STOP_OUT, MARGIN_CALL, LOGIN`.

Example timeline event (as returned by the REST timeline endpoint; webhook payloads mirror this):

```json
{ "details": "New login from IP address 203.0.113.24", "event": "LOGIN",
  "createdBy": null, "created": "2024-03-26T12:04:44.504Z" }
```

Payment events surface deposit/withdrawal status transitions (see `payments.md` for the status
lifecycle and the `FAILED` vs `FAILED_PAYMENT` distinction).

## SSO — One-Time-Token (OTT)

Log a user into the trading platform from your app **without** handling their password. (As of
March 2026 this OTT flow is the **only** supported SSO method — the legacy SSO was retired.)

`POST /v1/one-time-token`
```json
{ "email": "user@example.com", "validityTime": 30 }
```
- `email` — the account to log in. `validityTime` — token lifetime in **seconds**.
- Response gives a one-time token. Build the login URL:
  ```
  {platformURL}/?auth={oneTimeToken}
  ```
  e.g. `https://mtr-demo-prod.match-trader.com/?auth=...` — opening it logs the user in.

### Security & behaviour (gotchas)

- Requires the **"Create One-Time Token for Login"** API ACCESS right **and** a **whitelisted IP**.
  If your IP isn't whitelisted the WAF blocks the call before the app (HTML/connection error, not
  a clean JSON 401) — see `errors-and-troubleshooting.md`.
- **Single active token per email**: issuing a new token **invalidates all previous** tokens for
  that email. Only the latest works. Don't pre-generate and cache.
- Expired token → just request a new one. Keep `validityTime` short (e.g. 30 s) and redirect
  immediately.

## Direction note

OTT/SSO is **external app → Match-Trader platform** (one-way). It logs your user into the platform;
it is not a mechanism for the platform to authenticate into your app.
