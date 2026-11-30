# Prop Trading (v2)

> Prop endpoints were **upgraded to v2 in broker-api 1.28**. The old `v1` prop endpoints are
> deprecated — migrate. If you're stuck on v1, use the 1.27 docs and plan the move. Accessing prop
> requires the prop API permission on your key.

## Prop accounts vs forex accounts

There are two kinds of account in this API, created through different paths:

- **Forex / regular trading accounts** come from **offers**: pick an offer and create the account
  from it (`GET /v1/offers` → `POST /v1/accounts` with `offerUuid`); currency, leverage and group
  come from the offer→group mapping. See `accounts.md`.
- **Prop accounts** live in the prop system and are created and managed through the `v2/prop/*`
  endpoints below — including a real **`POST /v2/prop/prop-accounts`** create endpoint.

The thing to get right: **an offer creates a forex account, not a prop participant.** Calling
`POST /v1/accounts` with an `offerUuid` produces a plain forex trading account that the prop system
never sees — no challenge enrolment, no `propAccountUuid`. To create a prop account you use the prop
endpoints (or the Prop CRM buyer-onboarding / challenge-purchase flow, which calls the same backend).
So: **offers → forex, `v2/prop/*` → prop.**

## Creating a prop account (and creating it already paid)

`POST /v2/prop/prop-accounts` creates a prop account inside a challenge. Body (all optional):

| Field | Type | Notes |
|---|---|---|
| `challengeUuid` | string | which challenge to enrol the account in |
| `crmAccountUuid` | string | the CRM account (user) the prop account belongs to |
| `instantlyActive` | boolean | **`true` = create the account already active, skipping the challenge-fee payment.** This is how you get a prop account that is "already paid" in your CRM. |
| `phaseStep` | number | starting phase (e.g. `0`) |
| `discountCode` | string | apply a discount to the fee (e.g. a 100%-off code) |
| `addOnUuids` | string[] | add-ons to attach |

Response includes `id`, `login`, `email`, `created`, and `challengeDetails` with `status`,
`phaseStep`, and `challengeTargets` (`maxDailyLoss`, `maxLoss`, `profitTarget`, and their equity
levels). With `instantlyActive: true` the returned `status` is `ACTIVE_PARTICIPATING_IN_CHALLENGE`
rather than `CREATED_NOT_YET_PAID_CHALLENGE_FEE`.

If instead you want the normal pay-to-activate flow, leave `instantlyActive` off: the account starts
in `CREATED_NOT_YET_PAID_CHALLENGE_FEE`, you read the required amount via
`GET /v2/prop/prop-accounts/{propAccountUuid}/payments/deposits/amount`, and once the fee is paid the
account moves to `ACTIVE_PARTICIPATING_IN_CHALLENGE`. (For crypto fees the deposit may settle as
`FULLY_PAID` / `PARTIALLY_PAID` under the "Fixed Amount Book" mechanism — see `payments.md`.)

## Concepts

- A **Challenge** is the prop product: a multi-phase structure with targets, loss limits, an entry
  fee, and an optional profit split. It can be configured **in the Prop CRM**, and it can also be
  created/updated/deleted via the API (`POST/PUT/DELETE /v2/prop/challenges`). Each phase maps to an
  offer; phase progression is validated by the prop system. Phases 1–4 and Tournament create
  **demo** accounts; Funded and Instant Funding create **real** accounts — so a minimal 2-phase
  challenge needs three offers (Phase 1, Phase 2, Funded). With the Match-Trader Prop CRM the
  phase→offer wiring is configured there; you only touch offers when building your own flow.
- A **Prop Account** (`propAccountUuid`) is a participant's account inside a challenge/competition.
- A **Competition** is a ranked event; competition accounts join a competition.

## Endpoints (all under `v2/prop/...` unless noted)

### Prop accounts
| Call | Use |
|---|---|
| `GET /v2/prop/prop-accounts` | list prop accounts (Spring page envelope). Free-text filter is `search` — **not** `query` (see Prop V2 gotchas below) |
| `POST /v2/prop/prop-accounts` | **create** a prop account (see fields above; `instantlyActive` for already-paid) |
| `GET /v2/prop/prop-accounts/{propAccountUuid}` | account detail |
| `PUT /v2/prop/prop-accounts/{propAccountUuid}` | update a prop account |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/account-targets` | targets (may `404` if none) |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/failure-snapshot` | snapshot at failure (may `404`) |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/force-snapshot` | force a snapshot |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/evaluations/confirm` | confirm evaluation (pass) |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/evaluations/reject` | reject evaluation |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/evaluations/request` | submit an evaluation request (progress to next phase); no body, returns **204** |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/payments/deposits/amount` | amount to deposit to activate the challenge |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/payments/withdrawals/info` | max withdrawal info |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/payments/withdrawals/manual` | manual withdrawal (recalculates max daily loss) |

### Challenges, evaluations, add-ons, discounts, config
| Call | Use |
|---|---|
| `GET /v2/prop/challenges` | list challenges |
| `POST /v2/prop/challenges` | create a challenge |
| `GET /v2/prop/challenges/{challengeUuid}` | challenge detail |
| `PUT /v2/prop/challenges/{challengeUuid}` | update a challenge |
| `DELETE /v2/prop/challenges/{challengeUuid}` | delete a challenge |
| `GET /v2/prop/challenges/{challengeUuid}/add-ons` | challenge add-ons |
| `POST /v1/prop/challenge-statistics` | challenge statistics, all accounts in the challenge(s) (note: still `v1`) |
| `POST /v1/prop/accounts/{accountId}/challenge-statistics` | statistics for **one** prop account (same item shape). **Live-verified path** — the docs misprint it as `/v1/prop/{accountId}/challenge-statistics`, which 404s (`error://crm-api/path-not-found`) |
| `GET /v2/prop/add-ons` | list all add-ons (with `challengeModifiers` and `configuredChallenges`) |
| `GET /v2/prop/add-ons/{addOnUuid}` · `POST /v2/prop/add-ons` · `PUT …` · `DELETE …` | manage add-ons. Create requires `type`, `name`, `description` and `challengeModifiers.feeIncreasePercentage` |
| `GET /v2/prop/discounts` | discounts |
| `GET /v2/prop/evaluations` | evaluation requests list |
| `GET /v2/prop/broker-configuration` · `PUT …` | read/update prop broker configuration |

### `POST /v1/prop/challenge-statistics` — request/response shape (read before using)

This endpoint's body shape is easy to get wrong, and the error message doesn't help you fix it:

- **Request body is a bare JSON array of `challengeUuid` strings** — `["<challengeUuid>", ...]`.
  It is **not** an object (`{}` or `{"uuid": "..."}`), and the array elements are
  **`challengeUuid`**, not `propAccountUuid`, not `login`, and not `crmAccountUuid`.
- **The response is an *unscoped* Spring page envelope** — `{content, totalPages, totalElements,
  number, size}` — containing **every prop account belonging to the challenge(s) you asked
  about**, not just one. This endpoint has no filter down to a single login. For one account's
  stats, use the per-account variant
  **`POST /v1/prop/accounts/{accountId}/challenge-statistics`** (returns a single object of the
  same shape; live-verified path — the docs misprint it without the `/accounts/` segment, and
  that form 404s); otherwise page through with a generous `size` (e.g. `size=200`) and filter
  `content` client-side by `login` (note `tradingAccountId` is a UUID, not the login).
- **A wrong body shape always comes back as the same generic `400 "Failed to parse json"`**,
  whether the JSON you sent is syntactically valid or not. The failure is a **type mismatch**
  against the endpoint's expected `List<UUID>`, not a JSON-syntax error — so don't waste time
  re-validating JSON syntax when you see this; check that the body is an array of UUID strings
  first.
- Example payloads: `assets/example_challenge_statistics_request.json` (request) and
  `assets/example_challenge_statistics_response.json` (response).
- This endpoint returns **bulk-shaped data** (every account in a challenge) — treat it as the
  **200 req/min bulk tier**, not the 500 req/min standard tier, even though its path doesn't
  contain `-by-logins-or-groups`. See the rate-limit note in `SKILL.md`.

### Competitions
| Call | Use |
|---|---|
| `GET /v2/prop/competitions` | list competitions |
| `POST /v2/prop/competitions` | create a competition |
| `GET /v2/prop/competitions/{competitionUuid}` | competition detail |
| `PUT /v2/prop/competitions/{competitionUuid}` | update a competition |
| `GET /v2/prop/competitions/{competitionUuid}/ranking` | ranking |
| `GET /v2/prop/competition-accounts` | list competition accounts (all competitions) |
| `GET /v2/prop/competitions/{competitionUuid}/competition-accounts` | accounts in one competition; query `search`, `status`, `from`, `to`, `page`, `size`, `sort` |
| `POST /v2/prop/competitions/{competitionUuid}/competition-accounts` | create competition account |
| `GET /v2/prop/competitions/{competitionUuid}/competition-accounts/{competitionAccountUuid}` | one competition account |
| `PUT /v2/prop/competitions/{competitionUuid}/competition-accounts/{competitionAccountUuid}` | update it |
| `GET /v1/prop/competitions/{competitionUuid}/account-statistics` | stats for every account in the competition (still `v1`); Spring page, newest first; items carry `balance`, `equity`, `profit` and `maxDailyLoss`/`maxLoss` `{current, target}` |
| `GET /v1/prop/competitions/{competitionUuid}/accounts/{competitionAccountUuid}/account-statistics` | per-account stats (still `v1`) |

## Statuses (see `enums.md` for full lists)

- **Account-in-challenge**: `ACTIVE_PARTICIPATING_IN_CHALLENGE, ACTIVE_FUNDED,
  CREATED_NOT_YET_PAID_CHALLENGE_FEE, LOCKED_FAILED_CHALLENGE` (+ competition variants
  `AWAITING_COMPETITION_START, AWAITING_COMPETITION_FEE_NOT_PAID, ACTIVE_COMPETITION,
  LOCKED_FINISHED_COMPETITION, LOCKED_FAILED_COMPETITION`).
- **Evaluation**: `MAX_LOSS_REACHED, MAX_DAILY_LOSS_REACHED, PROFIT_TARGET_REACHED_OPEN_TRADES,
  PROFIT_TARGET_REACHED_NO_OPEN_TRADES`.

## Edge cases

- **Creating a competition account `500`** is often a **wrong `groupName`** (must match exactly,
  e.g. `testUSD`) or a **non-JSON body** (415 → 500). Discover groups via `GET /v1/group-names`.
- Real-time prop signals (account created, status/target/max-loss updates, evaluation status) are
  delivered via the **prop gRPC streams** — see `grpc-streaming.md`.

## Prop V2 gotchas

1. **`login` typing differs between Prop and Trading objects.** `PropAccountSummary.login` and
   `PropAccountDetails.login` are **numeric** (JSON number). `TradingAccount.login` (from
   `accounts.md` / `trading.md`) carries the **same value but as a string**. If you join a prop
   account to its trading account by `login`, normalize the type first (e.g. coerce both sides to
   string) — a strict `===`/type-checked comparison across the two shapes will silently never
   match.
2. **`POST /v1/prop/challenge-statistics` takes an id type it doesn't validate helpfully, and its
   response is unscoped.** Body is a bare array of `challengeUuid` strings — not
   `propAccountUuid`/`login`/`crmAccountUuid`, and not an object. The response is every account in
   the given challenge(s), Spring-paginated; for a single account use
   `POST /v1/prop/accounts/{accountId}/challenge-statistics` instead (note the `/accounts/`
   segment — the path printed in the docs omits it and 404s; which identifier `{accountId}`
   expects — propAccountUuid vs tradingAccountId — is not stated in the docs, confirm on your
   environment), or page through (`size=200`) and filter client-side by `login`. A wrong body shape always returns the same generic
   `400 "Failed to parse json"` regardless of whether the JSON itself parses — it's a type
   mismatch against `List<UUID>`, not a syntax error. Full detail above and in `endpoints.md`.
3. **`GET /v2/prop/prop-accounts/{propAccountUuid}/account-targets` returns `404` when there are
   no targets yet** — treat that as "no data", not a broken id. *Observed but unconfirmed:*
   whether the endpoint can also return `200` with a `null`/empty body for the same "no targets"
   situation has **not** been verified — don't assume `404` is the only "no data" shape until
   you've checked it against your own account/challenge.
4. **`GET /v2/prop/prop-accounts` free-text filter param is `search`, not `query`.** Sending
   `query` is **not rejected** — it comes back `200 OK` with the full, unfiltered list and no
   error or warning (silent no-op). If a "filtered" call returns the same row count as the
   unfiltered one, you likely used the wrong param name; check that `totalElements` actually
   shrank before trusting the filter.

## Prop V2 read objects

Field lists below come from the **official crm-api docs response schemas** and match
live-verified integrator captures (2026-07). Brokers cannot be assumed to add fields, but
treat any extra field you observe as informational. Types are informal (JSON Schema-ish).
Worked examples: `assets/example_prop_accounts_list_response.json`,
`example_prop_account_detail_response.json`, `example_challenge_statistics_response.json`,
`example_account_targets_response.json`, `example_failure_snapshot_response.json`.

**`PropAccountSummary`** — one item inside `GET /v2/prop/prop-accounts` → `content[]`
(Spring page envelope). Note: the id field is **`uuid`** (not `propAccountUuid`), phase is
**`phaseName` + `phaseStep`** (not a single `phase`), and there is **no balance/currency**
here — finance data lives on `TradingAccount.financeInfo` (a different call):

```json
{
  "uuid": "string (uuid)",
  "login": 500123,
  "name": "string",
  "email": "string",
  "crmAccountUuid": "string (uuid)",
  "challengeName": "string",
  "challengeUuid": "string (uuid)",
  "phaseName": "string",
  "phaseStep": 1,
  "status": "string — see enums.md: account-in-challenge status (10 values incl. AWAITING_PHASE_PAYMENT)",
  "readyForEvaluation": false,
  "created": "string (RFC 3339)",
  "updated": "string (RFC 3339)",
  "comment": "string — observed live; absent from the docs schema"
}
```

**`PropAccountDetails`** — `GET /v2/prop/prop-accounts/{propAccountUuid}`: same field set as
`PropAccountSummary` (minus `comment`, per docs). No balance/equity/currency here either.

**`ChallengeStatistics` response item** — one entry inside `content[]` of
`POST /v1/prop/challenge-statistics` (the per-account variant
`POST /v1/prop/accounts/{accountId}/challenge-statistics` — live-verified path, docs misprint it
without `/accounts/` — returns a single object of this same shape).
The P&L field is **`profit`**; limits/targets are **nested `{current, target}` objects** —
these are what challenge progress bars are built from. There is **no flat `status`** field:

```json
{
  "tradingAccountId": "string (uuid) — NOT the login",
  "login": 148013,
  "name": "string",
  "challengeName": "string",
  "phaseName": "string",
  "creationDate": "string (RFC 3339)",
  "initialBalance": 200000,
  "maxDailyLoss": { "current": 0, "target": 8000 },
  "maxLoss": { "current": 0, "target": 16000 },
  "profitTarget": { "current": 0, "target": 16000 },
  "profit": 0,
  "currency": "USD",
  "isFunded": false,
  "daysTraded": 0,
  "activeDays": 70
}
```

**`AccountTargets`** — `GET /v2/prop/prop-accounts/{propAccountUuid}/account-targets`
(404 = no targets set yet). Limits are **percentages**; absolute equity floors are nested
under **`targetLevels`**; the period field is `minimumTradingPeriod` (not `minTradingDays`):

```json
{
  "propAccountUuid": "string (uuid)",
  "login": 500123,
  "maxLossPercentage": 8,
  "maxDailyLossPercentage": 4,
  "dailyLossCalcType": "INITIAL | BALANCE | EQUITY | BALANCE_OR_EQUITY",
  "profitTargetPercentage": 8,
  "maxDailyProfitPercentage": 0,
  "minimumTradingPeriod": 5,
  "maximumTradingPeriod": 0,
  "initialBalance": 200000,
  "targetLevels": {
    "maxDailyLossEquityLevel": 192000,
    "maxLossEquityLevel": 184000,
    "profitTargetEquityLevel": 216000,
    "maxDailyProfitEquityLevel": 0,
    "activeDays": 70,
    "tradingDays": 12,
    "maxDailyLossCalculationBase": 200000
  }
}
```

**`FailureSnapshot`** — `GET /v2/prop/prop-accounts/{propAccountUuid}/failure-snapshot`
(404 = account has not failed / no snapshot). Docs-derived shape, not yet captured live:

```json
{
  "propAccountUuid": "string (uuid)",
  "login": 500123,
  "timestamp": "string (RFC 3339)",
  "accountFailureReason": "MAX_LOSS_REACHED — full value set unpublished, see enums.md",
  "openPositions": 0,
  "evalEquity": 183512.4,
  "maxDailyLoss": 8000,
  "maxLoss": 16000,
  "startingBalance": 200000,
  "activeDays": 70,
  "tradingDays": 12,
  "tradingPeriod": 30
}
```
