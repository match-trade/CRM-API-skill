# REST endpoint inventory (104 endpoints)

Auto-generated from the published CRM-API docs and cross-checked against live UAT. Exception: the 12 rows added in the 2026-11 docs sync (listed in `CHANGELOG.md`) are docs-derived and **not yet live-verified**. **Paths and methods are normalized** (the docs show some methods lower-cased and some paths with/without a leading slash — they are equivalent). All paths are relative to the environment base URL; prepend it and send `Authorization: Bearer <apiKey>`.

> `2xx` with body unless noted. `204` = success, empty body. `v2/*` = newer surface (Prop V2, platform-logs). Required params listed; everything else is optional. Full request/response field detail lives in the per-area reference files.
>
> **A `—` in "Required params" means the call takes no body/params at all.** If a call *does* take
> a body but every field in it happens to be optional, that's written out explicitly (e.g.
> `body: {} optional fields`) rather than left as `—` — don't read an empty dash as "has an
> optional body"; it means "no body".


## Accounts & Trading Accounts  (15)

| Method | Path | Required params | Returns |
|---|---|---|---|
| `GET` | `/v1/accounts` | query (all optional): query, page, size, sort, from, to, accountType | 200 |
| `POST` | `/v1/accounts` | body: email, password, personalDetails | 200 |
| `POST` | `/v1/accounts/account-managers` | — | 200 |
| `POST` | `/v1/accounts/bulk-delete` | — | 200 |
| `GET` | `/v1/accounts/by-email/{email}` | path: email | 200 |
| `GET` | `/v1/accounts/by-uuid/{accountUuid}` | path: accountUuid | 200 |
| `PATCH` | `/v1/accounts/{accountUuid}` | path: accountUuid | 200 |
| `GET` | `/v1/accounts/{accountUuid}/timeline-events` | path: accountUuid | 200 |
| `POST` | `/v1/accounts/{accountUuid}/trading-accounts` | path: accountUuid; body: offerUuid | 200 |
| `POST` | `/v1/change-password` | body: accountUuid, newPassword | 204 |
| `GET` | `/v1/trading-account` | query: systemUuid, login | 200 |
| `PATCH` | `/v1/trading-account` | query: systemUuid, login | 200 |
| `PUT` | `/v1/trading-account/leverage` | query: systemUuid, login; body: leverage | 204 |
| `GET` | `/v1/trading-accounts` | query (all optional): query, page, size (max 1000), sort, from, to | 200 |
| `POST` | `/v1/trading-accounts/bulk-delete` | body: systemUuid, logins | 200 |

## Trading: positions / orders / trading-data  (25)

| Method | Path | Required params | Returns |
|---|---|---|---|
| `GET` | `/v1/candles` | query: systemUuid, symbol, interval, from, to | 200 |
| `GET` | `/v1/symbols` | query: systemUuid, group | 200 |
| `POST` | `/v1/trading-accounts` | — | 200 |
| `POST` | `/v1/trading-accounts/correction-order/create` | body: systemUuid, login, instrument, volume, side, price | 200 |
| `DELETE` | `/v1/trading-accounts/pending-order/cancel` | body: systemUuid, login, instrument | 200 |
| `POST` | `/v1/trading-accounts/pending-order/create` | body: systemUuid, login, instrument, orderSide, volume | 200 |
| `POST` | `/v1/trading-accounts/positions/close` | body: systemUuid, login, closePositions | 200 |
| `POST` | `/v1/trading-accounts/positions/close-all` | body: systemUuid, logins | 200 |
| `POST` | `/v1/trading-accounts/positions/close-partially` | body: systemUuid, login, positionId, instrument, volume | 200 |
| `POST` | `/v1/trading-accounts/positions/edit` | body: systemUuid, login, id | 200 |
| `POST` | `/v1/trading-accounts/positions/open` | body: systemUuid, login, instrument, orderSide, volume | 200 |
| `POST` | `/v1/trading-accounts/positions/reopen` | body: systemUuid, login, positionId, closedDateTime | 200 |
| `GET` | `/v1/trading-accounts/trading-data/active-orders` | query: systemUuid, login | 200 |
| `POST` | `/v1/trading-accounts/trading-data/active-orders-by-ids` | — | 200 |
| `POST` | `/v1/trading-accounts/trading-data/balance-snapshots` | — | 200 |
| `GET` | `/v1/trading-accounts/trading-data/closed-positions` | query: systemUuid, login | 200 |
| `POST` | `/v1/trading-accounts/trading-data/closed-positions` | body: systemUuid, from, to | 200 |
| `POST` | `/v1/trading-accounts/trading-data/closed-positions-by-ids` | body: systemUuid, ids, from, to, login | 200 |
| `GET` | `/v1/trading-accounts/trading-data/ledgers` | query: systemUuid, login, types | 200 |
| `POST` | `/v1/trading-accounts/trading-data/ledgers` | body: systemUuid, types, logins, groups | 200 |
| `GET` | `/v1/trading-accounts/trading-data/open-positions` | query: systemUuid, login | 200 |
| `POST` | `/v1/trading-accounts/trading-data/open-positions` | body: systemUuid | 200 |
| `POST` | `/v1/trading-accounts/trading-data/open-positions-by-ids` | — | 200 |
| `POST` | `/v1/trading-accounts/trading-data/order-history` | body: systemUuid, statuses, logins | 200 |
| `POST` | `/v1/trading-accounts/trading-data/order-history-by-ids` | body: systemUuid, login, from, to, ids | 200 |

## Payments  (7)

| Method | Path | Required params | Returns |
|---|---|---|---|
| `POST` | `/v1/credit/in` | body: systemUuid, login, amount, comment | 204 |
| `POST` | `/v1/credit/out` | body: systemUuid, login, amount | 204 |
| `GET` | `/v1/deposits` | — | 200 |
| `POST` | `/v1/deposits/manual` | body: systemUuid, login, paymentGatewayUuid, amount | 200 |
| `GET` | `/v1/payment-gateways` | — | 200 |
| `GET` | `/v1/withdrawals` | — | 200 |
| `POST` | `/v1/withdrawals/manual` | body: systemUuid, login, paymentGatewayUuid, amount | 200 |

## Branches / Offers / Roles / Groups  (5)

| Method | Path | Required params | Returns |
|---|---|---|---|
| `GET` | `/v1/branches` | — | 200 |
| `GET` | `/v1/group-names` | query: systemUuid | 200 |
| `POST` | `/v1/groups` | query: systemUuid; body: names | 200 |
| `GET` | `/v1/offers` | — | 200 |
| `GET` | `/v1/roles` | — | 200 |

## CRM: notes / tasks / leads / notifications  (4)

| Method | Path | Required params | Returns |
|---|---|---|---|
| `POST` | `/v1/lead-statuses` | — | 200 |
| `POST` | `/v1/note` | body: accountUuid, type | 200 |
| `POST` | `/v1/task` | body: accountUuid, type, startDate, status, accountManagerUuid | 200 |
| `POST` | `/v1/user-notifications` | — | 200 |

## Social Trading  (2)

| Method | Path | Required params | Returns |
|---|---|---|---|
| `GET` | `/v1/social-trading/money-managers-statistics` | — | 200 |
| `GET` | `/v1/social-trading/single-money-manager-statistics` | query: systemUuid, login | 200 |

## Prediction Market  (3)

| Method | Path | Required params | Returns |
|---|---|---|---|
| `GET` | `/v1/bets` | — | 200 |
| `GET` | `/v1/bets/{uuid}` | — | 200 |
| `GET` | `/v1/bets/{uuid}/outcomes` | — | 200 |

## Prop Trading (v2)  (42)

> These are the surface for prop accounts. Prop accounts are **not** created from offers — creating
> an account from an offer (`POST /v1/accounts`) makes a plain forex account, not a prop participant.
> But prop accounts **are** creatable via the API: `POST /v2/prop/prop-accounts` (use
> `instantlyActive: true` to create one already active / fee-paid). Challenges, competitions and
> add-ons are also creatable here. See `accounts.md` and `prop.md`.

| Method | Path | Required params | Returns |
|---|---|---|---|
| `POST` | `/v1/prop/challenge-statistics` | body: array of `challengeUuid` strings (required) — **not** `propAccountUuid`/`login`/`crmAccountUuid`; response is an unscoped Spring page of every account in the challenge(s), see `prop.md` | 200,400 |
| `POST` | `/v1/prop/accounts/{accountId}/challenge-statistics` | statistics for one prop account (single object, same item shape as above) — see `prop.md`. Live-verified path; the docs' printed form without `/accounts/` 404s (`error://crm-api/path-not-found`) | 200 |
| `GET` | `/v1/prop/competitions/{competitionUuid}/account-statistics` | path: competitionUuid | 200,400,401,403,500 |
| `GET` | `/v1/prop/competitions/{competitionUuid}/accounts/{competitionAccountUuid}/account-statistics` | path: competitionUuid, competitionAccountUuid | 200,400,401,403,500 |
| `GET` | `/v2/prop/add-ons` | — | 200 |
| `POST` | `/v2/prop/add-ons` | body: type, name, description, challengeModifiers (incl. feeIncreasePercentage) | 200 |
| `DELETE` | `/v2/prop/add-ons/{addOnUuid}` | — | 204 |
| `GET` | `/v2/prop/add-ons/{addOnUuid}` | — | 200 |
| `PUT` | `/v2/prop/add-ons/{addOnUuid}` | body: name, description, challengeModifiers | 200 |
| `GET` | `/v2/prop/broker-configuration` | — | 200 |
| `PUT` | `/v2/prop/broker-configuration` | — | 200 |
| `GET` | `/v2/prop/challenges` | — | 200 |
| `POST` | `/v2/prop/challenges` | — | 200 |
| `DELETE` | `/v2/prop/challenges/{challengeUuid}` | — | 200 |
| `GET` | `/v2/prop/challenges/{challengeUuid}` | — | 200 |
| `PUT` | `/v2/prop/challenges/{challengeUuid}` | — | 200 |
| `GET` | `/v2/prop/challenges/{challengeUuid}/add-ons` | — | 200 |
| `GET` | `/v2/prop/competition-accounts` | — | 200,400,401,403,500 |
| `GET` | `/v2/prop/competitions` | — | 200,400,401,403,500 |
| `POST` | `/v2/prop/competitions` | body: name | 200 |
| `GET` | `/v2/prop/competitions/{competitionUuid}` | path: competitionUuid | 200 |
| `PUT` | `/v2/prop/competitions/{competitionUuid}` | path: competitionUuid; body: name | 200 |
| `GET` | `/v2/prop/competitions/{competitionUuid}/competition-accounts` | path: competitionUuid | 200 |
| `POST` | `/v2/prop/competitions/{competitionUuid}/competition-accounts` | — | 200 |
| `GET` | `/v2/prop/competitions/{competitionUuid}/competition-accounts/{competitionAccountUuid}` | path: competitionUuid, competitionAccountUuid | 200,400,401,403,500 |
| `PUT` | `/v2/prop/competitions/{competitionUuid}/competition-accounts/{competitionAccountUuid}` | — | 200 |
| `GET` | `/v2/prop/competitions/{competitionUuid}/ranking` | — | 200 |
| `GET` | `/v2/prop/discounts` | — | 200 |
| `GET` | `/v2/prop/evaluations` | — | 200 |
| `GET` | `/v2/prop/prop-accounts` | query: `search` (free-text; **not** `query` — see `prop.md` Prop V2 gotchas), page, size, sort | 200 |
| `POST` | `/v2/prop/prop-accounts` | body (all optional): challengeUuid, crmAccountUuid, instantlyActive, phaseStep, discountCode, addOnUuids | 200 |
| `GET` | `/v2/prop/prop-accounts/{propAccountUuid}` | — | 200 |
| `PUT` | `/v2/prop/prop-accounts/{propAccountUuid}` | body: phaseStep | 200 |
| `GET` | `/v2/prop/prop-accounts/{propAccountUuid}/account-targets` | — | 200,404 |
| `POST` | `/v2/prop/prop-accounts/{propAccountUuid}/evaluations/confirm` | — | 200 |
| `POST` | `/v2/prop/prop-accounts/{propAccountUuid}/evaluations/reject` | — | 200 |
| `POST` | `/v2/prop/prop-accounts/{propAccountUuid}/evaluations/request` | — | 204 |
| `GET` | `/v2/prop/prop-accounts/{propAccountUuid}/failure-snapshot` | — | 200,404 |
| `POST` | `/v2/prop/prop-accounts/{propAccountUuid}/force-snapshot` | — | 200 |
| `GET` | `/v2/prop/prop-accounts/{propAccountUuid}/payments/deposits/amount` | — | 200 |
| `GET` | `/v2/prop/prop-accounts/{propAccountUuid}/payments/withdrawals/info` | — | 200 |
| `POST` | `/v2/prop/prop-accounts/{propAccountUuid}/payments/withdrawals/manual` | body: amount | 200 |

## Platform logs  (1)

| Method | Path | Required params | Returns |
|---|---|---|---|
| `POST` | `/v2/platform-logs` | — | 200 |

_Total: 104 endpoints._
