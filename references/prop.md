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
  offer; phase progression is validated by the prop system.
- A **Prop Account** (`propAccountUuid`) is a participant's account inside a challenge/competition.
- A **Competition** is a ranked event; competition accounts join a competition.

## Endpoints (all under `v2/prop/...` unless noted)

### Prop accounts
| Call | Use |
|---|---|
| `GET /v2/prop/prop-accounts` | list prop accounts |
| `POST /v2/prop/prop-accounts` | **create** a prop account (see fields above; `instantlyActive` for already-paid) |
| `GET /v2/prop/prop-accounts/{propAccountUuid}` | account detail |
| `PUT /v2/prop/prop-accounts/{propAccountUuid}` | update a prop account |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/account-targets` | targets (may `404` if none) |
| `GET /v2/prop/prop-accounts/{propAccountUuid}/failure-snapshot` | snapshot at failure (may `404`) |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/force-snapshot` | force a snapshot |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/evaluations/confirm` | confirm evaluation (pass) |
| `POST /v2/prop/prop-accounts/{propAccountUuid}/evaluations/reject` | reject evaluation |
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
| `POST /v1/prop/challenge-statistics` | challenge statistics (note: still `v1`) |
| `GET /v2/prop/add-ons/{addOnUuid}` · `POST /v2/prop/add-ons` · `PUT …` · `DELETE …` | manage add-ons |
| `GET /v2/prop/discounts` | discounts |
| `GET /v2/prop/evaluations` | evaluation requests list |
| `GET /v2/prop/broker-configuration` · `PUT …` | read/update prop broker configuration |

### Competitions
| Call | Use |
|---|---|
| `GET /v2/prop/competitions` | list competitions |
| `POST /v2/prop/competitions` | create a competition |
| `GET /v2/prop/competitions/{competitionUuid}` | competition detail |
| `PUT /v2/prop/competitions/{competitionUuid}` | update a competition |
| `GET /v2/prop/competitions/{competitionUuid}/ranking` | ranking |
| `GET /v2/prop/competition-accounts` | list competition accounts |
| `POST /v2/prop/competitions/{competitionUuid}/competition-accounts` | create competition account |
| `GET /v2/prop/competitions/{competitionUuid}/competition-accounts/{competitionAccountUuid}` | one competition account |
| `PUT /v2/prop/competitions/{competitionUuid}/competition-accounts/{competitionAccountUuid}` | update it |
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
