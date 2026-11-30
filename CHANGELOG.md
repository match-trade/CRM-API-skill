# Changelog

All notable changes to the Match-Trader CRM-API Integration Kit are documented here.
This project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added (synced with the published CRM-API docs, 2026-11-24)
- Endpoint inventory: 12 endpoints that were in the official docs but missing from the
  inventory — `GET /v1/accounts`, `POST /v1/accounts/{accountUuid}/trading-accounts`,
  `GET /v1/trading-accounts`, `POST /v1/trading-accounts/bulk-delete`,
  `GET /v1/trading-accounts/trading-data/ledgers`, `GET /v1/symbols`, `GET /v1/candles`,
  `POST /v1/groups`, `GET /v2/prop/add-ons`,
  `GET /v2/prop/competitions/{competitionUuid}/competition-accounts`,
  `GET /v1/prop/competitions/{competitionUuid}/account-statistics`,
  `POST /v2/prop/prop-accounts/{propAccountUuid}/evaluations/request`. Docs-derived, not
  live-verified.
- `references/trading.md`: symbols, group details, candles and the single-account ledgers call.
- `references/accounts.md`: trading-account bulk delete (soft delete, `errorDetails`), roles and
  what IB functionality the API exposes.
- `references/environments.md`: the mandatory production conformance test and its checklist.
- `references/authentication.md`: backend Admin/Manager token + HMAC are not CRM-API keys.
- `references/prop.md`: phase → offer mapping (demo vs real phases), add-on list, competition
  accounts and competition-wide statistics, evaluation request.

### Fixed
- Endpoint count corrected: the inventory listed 92 rows but was headed "91"; it now has 104.
- Required params aligned with the docs: `phaseStep` on `PUT /v2/prop/prop-accounts/{uuid}`,
  `type` on `POST /v2/prop/add-ons`, `name` on `POST`/`PUT /v2/prop/competitions`.
- **Per-account challenge-statistics path corrected** to
  `POST /v1/prop/accounts/{accountId}/challenge-statistics` (live-verified). The previous
  entry used the path as printed in the docs, `/v1/prop/{accountId}/challenge-statistics`,
  which does not exist — it 404s with `error://crm-api/path-not-found`.
- **All Prop V2 / trading example payloads rebuilt from the official crm-api docs response
  schemas** (cross-checked against live-verified integrator findings). The previous examples
  were reconstructed, not captured, and had wrong field names/shapes: prop accounts use `uuid`
  (not `propAccountUuid`) and `phaseName`+`phaseStep` (not `phase`), and carry no
  balance/currency; challenge-statistics items use `profit` and nested
  `maxDailyLoss`/`maxLoss`/`profitTarget` `{current, target}` objects (no `netProfit`,
  `maxDrawdown` or flat `status`); account-targets returns percentage fields,
  `minimumTradingPeriod` and a nested `targetLevels` object (no `minTradingDays`,
  `currentNetProfit`, `currentTradingDays`); the trading-account object includes `created`,
  `accountInfo`, `offerUuid`, `commissionUuid`, `group`, `leverage`; open-positions items use
  `id`/`symbol`+`alias`/`side` with `stopLoss`, `takeProfit`, `netProfit`, `margin` and a nested
  partials `positions[]` array. Each example file now states its provenance in `_comment`.
- `references/prop.md` "Prop V2 read objects" rewritten to the docs-confirmed shapes;
  documented the per-account variant (path corrected above).
- `references/pagination-filtering.md`: "(verified live)" now applies only to
  `v2/prop/prop-accounts`; the other `v2/prop/*` list endpoints are marked docs-derived.
- `references/enums.md`: added the 10th account-in-challenge status `AWAITING_PHASE_PAYMENT`,
  the `dailyLossCalcType` enum, and an honest `accountFailureReason` entry (full value set
  unpublished).

### Added
- `assets/example_failure_snapshot_response.json` + failure-snapshot shape in `prop.md`
  (docs-derived; 404 = no data).

### Earlier unreleased changes

### Fixed
- `POST /v1/prop/challenge-statistics` was badly under-documented: the body is a bare array of
  `challengeUuid` strings (not `propAccountUuid`/`login`/`crmAccountUuid`, not an object), and the
  response is an **unscoped** Spring page of every account in the challenge(s) — there's no
  server-side single-account filter. Documented the recurring, unhelpful
  `400 "Failed to parse json"` you get from any wrong body shape. Added
  `GET /v2/prop/prop-accounts` (previously missing from the endpoint inventory) and documented
  that its free-text filter param is `search`, not `query` — `query` is silently ignored (`200`,
  full unfiltered list, no error).
- Endpoint inventory: 80 → 81 endpoints (added the missing `prop-accounts` list call); clarified
  what an empty `—` means in the "Required params" column.

### Added
- `references/prop.md`: "Prop V2 gotchas" section (login typing Prop-vs-Trading, the
  challenge-statistics pitfall, account-targets 404 behaviour, prop-accounts `search` param) and a
  best-effort partial shape reference for `PropAccountSummary` / `PropAccountDetails` /
  `ChallengeStatistics` response items.
- `assets/`: read-only Prop V2 example payloads (prop-accounts list, prop-account detail,
  account-targets, trading-account, open-positions) and challenge-statistics request/response
  examples.
- `references/pagination-filtering.md`: added the `v2/prop/*` list endpoints to the Spring-page
  envelope table and documented the `search` vs `query` param split.
- `references/code-examples.md`: a fuller TypeScript client example with auth-scheme fallback on
  401/403, HTML-vs-JSON error detection, and 429/5xx backoff, matching `crm_api.py`.
- `SKILL.md`: rate-limit tiering note (bulk-shaped responses count against the 200/min tier even
  without `-by-logins-or-groups` in the path) and a "worked JSON example?" column + section anchors
  in the reference-file routing table.

## [1.0.0] — 2026-06-17

Initial release.

### Added
- Python client (`scripts/crm_api.py`, `CrmApiClient`) — zero-dependency (stdlib only):
  Bearer authentication, automatic JSON `Content-Type`, RFC-7807 `problem+json` error
  parsing, HTML-vs-JSON error discrimination, Spring page pagination helpers, and
  retry-with-backoff on `429`/`5xx`.
- Connectivity & authentication smoke test (`scripts/smoke_test.py`).
- gRPC streaming quickstart template (`scripts/grpc_quickstart.py`).
- Reference documentation: environments, authentication, full 81-endpoint REST inventory,
  accounts & trading accounts, payments, trading, Prop Trading v2, Prediction Market,
  gRPC streaming, CRM events & SSO, pagination/filtering, enum catalogue, error model &
  troubleshooting, and cURL/Node.js/PHP examples.
- Example payloads and an idempotent webhook receiver template (`assets/`).

### Verified
- Authentication scheme and connectivity confirmed against the UAT environment
  (`https://crm-api-demo.match-trader.com`): `Authorization: Bearer <apiKey>`,
  `GET /v1/offers` → `200`, pagination and error-envelope parsing exercised live.

### Notes
- Covers CRM-API REST `v1`/`v2` and the gRPC streaming services. Prop Trading uses `v2`
  endpoints (the `v1` Prop surface is deprecated).
