# Pagination, sorting, filtering

## Two response envelope shapes

**1. Named-wrapper lists (NOT paginated)** — return the whole list under a named key:

| Endpoint | Wrapper key |
|---|---|
| `GET /v1/offers` | `offers` |
| `GET /v1/payment-gateways` | `paymentGateways` |
| `GET /v1/branches` | `branches` |
| `GET /v1/roles` | `roles` |
| `GET /v1/accounts/{uuid}/timeline-events` | `timelineEvents` |

```json
{ "offers": [ { "uuid": "...", "name": "QFX Demo", ... } ] }
```
These still accept `sort`, `from`, `to` but ignore `page`/`size` (they're not paged).

**2. Spring page envelope (paginated)** — `accounts`, `deposits`, `withdrawals`, `trading-accounts`
(GET list), `platform-logs`, and the `v2/prop/*` list endpoints — `v2/prop/prop-accounts`
(verified live), plus `v2/prop/competition-accounts`, `v2/prop/competitions`,
`v2/prop/evaluations`, `v2/prop/discounts`, `v2/prop/challenges/{challengeUuid}/add-ons`
(per the official docs — not independently verified live):

```json
{ "content": [ ... ], "totalPages": 4, "totalElements": 37, "number": 0, "size": 10 }
```

`POST /v1/prop/challenge-statistics` also returns this envelope, but **unscoped** — `content`
holds every account in the requested challenge(s), not one account. See `prop.md`.

`scripts/crm_api.py` handles both: `get()` returns the raw dict; `paginate()` / `iter_items()` walk
the `content` envelope automatically and yield the named-wrapper lists as-is.

## Query parameters

| Param | Default | Applies to | Notes |
|---|---|---|---|
| `page` | `0` | paged lists | 0-indexed |
| `size` | `10` | paged lists | page size |
| `sort` | `created,desc` | most lists | format `field,asc` or `field,desc` |
| `from` / `to` | — | most lists | RFC-3339 date-time window; UTC `Z` |
| `query` | — | accounts, deposits, withdrawals, trading-accounts | free-text search |
| `search` | — | `GET /v2/prop/prop-accounts` | free-text search — **this endpoint uses `search`, not `query`.** Sending `query` here is not an error: you get `200 OK` back with the full, unfiltered result set (silent no-op). There's no warning in the response — the only tell is that `totalElements` doesn't shrink. Verify manually. |
| `accountType` | — | `GET /v1/accounts` | e.g. `ALL` |

Example: `GET /v1/deposits?page=0&size=50&sort=created,desc&from=2026-05-01T00:00:00Z&to=2026-06-17T23:59:59Z`

## "by-logins-or-groups" POST filters (trading-data)

The bulk trading-data reads are **POST** with a JSON body, not query params:

```json
{ "systemUuid":"...", "logins":["123","456"], "groups":["testUSD"],
  "from":"2026-01-01T00:00:00.000Z", "to":"2026-06-17T00:00:00.000Z",
  "includeLocked":false, "includeBlocked":false, "limit":100 }
```
These count against the **200 req/min** bulk limit.

## Gotchas

- **Omit empty filters.** Sending `from:""`, `to:""`, or a blank required param can yield `400`
  ("Required query parameter '…' is not present") or `500`. The client drops `None`/`""` for you;
  if you build requests by hand, leave the key out entirely.
- **Don't assume the list is "yours"** in the shared sandbox (partnerID 0) — filter by the
  logins/emails/UUIDs you created.
- Timestamps in responses may carry nanoseconds — parse leniently.
