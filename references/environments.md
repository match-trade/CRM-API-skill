# Environments, base URLs, limits, time

## Base URLs

| Environment | REST base URL | gRPC host : port |
|---|---|---|
| Sandbox / UAT (shared) | `https://crm-api-demo.match-trader.com` | `grpc-broker-api-demo.match-trader.com : 8083` |
| Production | broker-specific — issued together with your production API key | broker-specific : 8083 |

There is no single public production host: each broker gets its own. The sandbox host above
is the shared demo every integrator uses.

## partnerID

- Every operation runs inside one **`partnerID`** (one broker). **Your partnerID is encoded in
  the token**, so you never pass it explicitly — but you will see `partnerId` echoed in many
  responses.
- **Sandbox `partnerID = 0` and is shared by all integrators.** You will see data created by
  other people, and they can see yours. Consequences:
  - Don't store sensitive/real data in sandbox.
  - When listing (accounts, deposits, positions…), filter to the emails/logins/UUIDs you created;
    don't assume the list is "yours".
  - IDs like the `Default` branch and the demo `systemUuid` are shared constants in the sandbox.

## Time & formats

- Server time is **GMT (UTC+0)**.
- All time fields are **RFC 3339** — e.g. `2024-01-13T09:20:04.651Z`. Requests typically use
  millisecond precision; **responses sometimes return nanoseconds** (`2026-05-18T13:59:25.228760Z`)
  — parse defensively (don't assume exactly 3 fractional digits).
- Always send the trailing `Z` (or an explicit offset). A naive `2026-06-17 14:00:00` will be
  rejected or misinterpreted.

## Rate limits

- **500 requests / minute** for standard endpoints.
- **200 requests / minute** for bulk and resource-intensive endpoints (e.g. `*-by-logins-or-groups`,
  trading-data, bulk-delete, platform-logs).
- Per-token limits can be configured lower for a given broker. If you exceed a limit you should
  expect a `429`; the client in `scripts/crm_api.py` retries `429`/`5xx` with backoff (honouring
  `Retry-After` when present). For high-volume monitoring use the **gRPC streams** instead of
  polling REST.

## REST vs gRPC — when to use which

- **REST** — everything transactional and request/response: accounts, payments, trading actions,
  reads, configuration. Start here.
- **gRPC** (server-streaming) — live feeds: equity/balance, quotations, position/order updates,
  ledgers, account/group/symbol changes, trading events, and CRM event streams (deposits,
  withdrawals, logins, notes, tasks, manager-assignments). See `grpc-streaming.md`.

## Versioning notes

- Most endpoints are `v1/*`. **Prop Trading is `v2/*`** (upgraded in broker-api 1.28); the old
  v1 prop endpoints are deprecated — migrate. `platform-logs` is `v2/*`.
- Systems are restricted to **QFX** type on current releases; MT4/MT5-specific behaviour through
  this API is limited. Treat `systemType` values (`MT4`/`MT5`/`QFX`) as read-only metadata.

## Going to production — conformance test (mandatory)

Before a third-party integration is approved for production, Match-Trade requires a **conformance
test**: make a copy of the conformance test spreadsheet linked from the
[Conformance Testing](https://app.theneo.io/match-trade/crm-api/introduction/crm-integration/conformance)
docs page, run each case, mark it `Passed` / `Not passed` / `Unsupported`, and share it with the
Match-Trade integration team for review. The checklist it covers:

- API key + base URL obtained from the broker; connection verified (`GET /v1/offers` → `200`).
- Offers documented; payment gateways retrieved; gateway currency matches the planned
  trading-account currency.
- Account-existence check before create (`GET /v1/accounts/by-email/{email}`) to prevent duplicates.
- Test user account created, plus a trading account linked to it.
- Manual-gateway deposit and withdrawal tested, and both verified on the trading account.
- Platform login works with the created credentials.
- Error handling on every call; rate limits respected (500 / 200 req/min); monitoring of response
  times and errors in place.
