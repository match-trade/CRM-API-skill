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
