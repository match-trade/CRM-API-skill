# Prop Trading (v2)

> Prop endpoints were **upgraded to v2 in broker-api 1.28**. The old `v1` prop endpoints are
> deprecated — migrate. If you're stuck on v1, use the 1.27 docs and plan the move. Accessing prop
> requires the prop API permission on your key.

## Concepts

- A **Challenge** is the prop product: a multi-phase structure with targets, loss limits, an entry
  fee, and an optional profit split. Each **phase maps to its own Offer** (Phases 1–4 / Tournament
  → demo accounts; Funded / Instant Funding → real accounts). A minimal 2-phase challenge needs 3
  offers (Phase 1, Phase 2, Funded).
- A **Prop Account** (`propAccountUuid`) is a participant's account inside a challenge/competition.
- A **Competition** is a ranked event; competition accounts join a competition.
- If you use the **Match-Trader Prop CRM**, the whole challenge structure is configured there and
  phase progression is validated automatically — offers become largely irrelevant at that level.
  Offers matter mainly when integrating via API **outside** the Prop CRM.

## Endpoints (all under `v2/prop/...`)

### Prop accounts
| Call | Use |
|---|---|
| `GET /v2/prop/prop-accounts` | list prop accounts (Spring page envelope). Free-text filter is `search` — **not** `query` (see Prop V2 gotchas below) |
| `GET /v2/prop/prop-accounts/{propAccountUuid}` | account detail |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/account-targets` | targets (may `404` if none) |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/failure-snapshot` | snapshot at failure (may `404`) |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/force-snapshot` | force a snapshot |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/evaluations/confirm` | confirm evaluation (pass) |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/evaluations/reject` | reject evaluation |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/payments/deposits/amount` | amount to deposit |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/payments/withdrawals/info` | max withdrawal info |

### Challenges, evaluations, config
| Call | Use |
|---|---|
| `GET /v2/prop/challenges/{challengeUuid}` | challenge detail |
| `GET /v2/prop/challenges/{challengeUuid}/add-ons` | challenge add-ons |
| `DELETE /v2/prop/challenges/{challengeUuid}` | delete challenge |
| `GET /v2/prop/add-ons/{addOnUuid}` · `PUT …` · `DELETE …` | manage an add-on |
| `GET /v2/prop/discounts` | discounts |
| `GET /v2/prop/evaluations` | evaluation requests list |
| `POST /v1/prop/challenge-statistics` | challenge statistics (note: still `v1`) |
| `GET /v2/prop/broker-configuration` · `PUT …` | read/update prop broker configuration |

### `POST /v1/prop/challenge-statistics` — request/response shape (read before using)

This endpoint's body shape is easy to get wrong, and the error message doesn't help you fix it:

- **Request body is a bare JSON array of `challengeUuid` strings** — `["<challengeUuid>", ...]`.
  It is **not** an object (`{}` or `{"uuid": "..."}`), and the array elements are
  **`challengeUuid`**, not `propAccountUuid`, not `login`, and not `crmAccountUuid`.
- **The response is an *unscoped* Spring page envelope** — `{content, totalPages, totalElements,
  number, size}` — containing **every prop account belonging to the challenge(s) you asked
  about**, not just one. There is **no server-side filter down to a single account/login**. To
  find one account's stats: page through with a generous `size` (e.g. `size=200`) and filter
  `content` client-side by `login` / `tradingAccountId`.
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
| `GET /v2/prop/competition-accounts` | list competition accounts |
| `POST /v2/prop/competitions/{competitionUuid}/competition-accounts` | create competition account |
| `GET /v2/prop/competitions/{competitionUuid}/competition-accounts/{competitionAccountUuid}` | one competition account |
| `PUT /v2/prop/competitions/{competitionUuid}/competition-accounts/{competitionAccountUuid}` | update it |
| `GET /v2/prop/competitions/{competitionUuid}/ranking` | ranking |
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
- Competition-account creation may also need a matching request **in the CRM** depending on setup.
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
   the given challenge(s), Spring-paginated; page through (`size=200`) and filter client-side by
   `login`/`tradingAccountId`. A wrong body shape always returns the same generic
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

## Prop V2 read objects (partial shapes)

Best-effort field lists for the objects you'll hit most when building read-only Prop V2
integrations. These are **not exhaustive** — brokers can configure additional fields — but cover
what's documented elsewhere in this skill (see `accounts.md` `financeInfo`, `enums.md` for the
status enums). Types are informal (JSON Schema-ish), not a formal schema file.

**`PropAccountSummary`** — one item inside `GET /v2/prop/prop-accounts` → `content[]`:

```json
{
  "propAccountUuid": "string (uuid)",
  "challengeUuid": "string (uuid)",
  "login": 500123,
  "status": "string — see enums.md: account-in-challenge status",
  "phase": 1,
  "balance": 10000.0,
  "currency": "USD"
}
```

**`PropAccountDetails`** — `GET /v2/prop/prop-accounts/{propAccountUuid}`:

```json
{
  "propAccountUuid": "string (uuid)",
  "challengeUuid": "string (uuid)",
  "login": 500123,
  "status": "string — see enums.md: account-in-challenge status",
  "phase": 1,
  "balance": 10000.0,
  "equity": 10120.5,
  "currency": "USD",
  "created": "string (RFC 3339)"
}
```

**`ChallengeStatistics` response item** — one entry inside `content[]` of
`POST /v1/prop/challenge-statistics`:

```json
{
  "propAccountUuid": "string (uuid)",
  "login": 500123,
  "tradingAccountId": "string — same value as TradingAccount.login, but as a string",
  "status": "string — see enums.md: account-in-challenge status",
  "netProfit": 245.30,
  "maxDrawdown": -3.2,
  "tradingDays": 12
}
```
