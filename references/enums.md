# Enum catalogue

Enums are **context-scoped** — the same field name (`status`, `type`) means different things on
different endpoints. Always match the enum to the endpoint. Values are **case-sensitive**.

## Accounts

| Field | Endpoint(s) | Values |
|---|---|---|
| `clientType` / `type` | create/read account | `RETAIL` (default), `PROFESSIONAL`, `EXPERIENCED` |
| `verificationStatus` | account | `NEW`, `PENDING_VERIFICATION`, `VERIFIED`, `UNVERIFIED`, `REJECTED`, `BLOCKED` |
| `accountType` | trading account | `REAL`, `DEMO` |
| `access` | trading account | `FULL`, `CLOSE_ONLY`, `TRADING_DISABLED`, `TRADING_AND_LOGIN_DISABLED` |

## Payments

| Field | Values |
|---|---|
| deposit/withdrawal `status` | `NEW`, `AWAITING_CONFIRMATION`, `PROCESSING`, `PROCESSING_PAYMENT`, `BOOKED`, `DONE`, `FULLY_PAID`, `PARTIALLY_PAID`, `REJECTED`, `FAILED`, `FAILED_PAYMENT`, `CANCELLED_BY_USER` |
| gateway `method` | `MANUAL`, plus PSP-specific methods |
| gateway `feeType` | `NONE`, `TIERED`, … |
| ledger REST `types` | `DEPOSIT`, `WITHDRAWAL`, `CREDIT_IN`, `CREDIT_OUT`, `AGENT_COMMISSION` |

## CRM (notes / tasks / leads / timeline)

| Field | Values |
|---|---|
| note `type` | `NOTE`, `CALL` |
| task `type` | `TASK`, `CALL_ASSIGNMENT` |
| task `status` | `TO_DO`, `IN_PROGRESS`, `DONE` |
| timeline `event` | `VOIP_CALL`, `NOTE`, `TASK_CALL`, `TASK`, `LEAD_ASSIGNMENT`, `FAILED_DEPOSIT`, `SUCCESSFUL_DEPOSIT`, `WITHDRAWAL_TO_CONFIRM`, `STOP_LOSS`, `TAKE_PROFIT`, `ORDER_ACTIVATION`, `STOP_OUT`, `MARGIN_CALL`, `LOGIN` |

## Trading

| Field | Values |
|---|---|
| `orderSide` / `side` | `BUY`, `SELL` |
| pending order `type` | `LIMIT`, `STOP` |
| order `statuses` (history) | `FILLED`, `CANCELLED`, `REJECTED`, `ADDED`, `ACTIVE_ORDER_PRICE_EDITED` |
| `sort` direction | `asc`, `desc` |
| system `systemType` | `MT4`, `MT5`, `QFX` (current releases: QFX) |

## Prop

| Field | Values |
|---|---|
| account-in-challenge `status` | `ACTIVE_PARTICIPATING_IN_CHALLENGE`, `ACTIVE_FUNDED`, `CREATED_NOT_YET_PAID_CHALLENGE_FEE`, `LOCKED_FAILED_CHALLENGE`, `AWAITING_COMPETITION_START`, `AWAITING_COMPETITION_FEE_NOT_PAID`, `ACTIVE_COMPETITION`, `LOCKED_FINISHED_COMPETITION`, `LOCKED_FAILED_COMPETITION`, `AWAITING_PHASE_PAYMENT` (10th value, REST docs only — absent from the prop gRPC enum below) |
| evaluation `status` | `MAX_LOSS_REACHED`, `MAX_DAILY_LOSS_REACHED`, `PROFIT_TARGET_REACHED_OPEN_TRADES`, `PROFIT_TARGET_REACHED_NO_OPEN_TRADES` |
| `accountFailureReason` (failure-snapshot) | Docs show only the example `MAX_LOSS_REACHED`; the full value set is **not published**. Expect at least the failure-type evaluation values (`MAX_LOSS_REACHED`, `MAX_DAILY_LOSS_REACHED`) — treat other values as possible and log unknowns instead of failing. |
| `dailyLossCalcType` (account-targets) | `INITIAL`, `BALANCE`, `EQUITY`, `BALANCE_OR_EQUITY` |
| challenge `type` | `DEFAULT`, `COMPETITION` |

## gRPC enums (proto)

| Enum | Values (name = number) |
|---|---|
| `PBOrderSideExternal` | `BUY=0`, `SELL=1` |
| `PBPendingTypeExternal` | `UNTYPE=0`, `LIMIT=1`, `STOP=2` |
| `PBRequestUpdateTypeExternal` | `NEW=0`, `UPDATE=1`, `CLOSED=2`, `PROFIT_CHANGE=3`, `PARTIALLY_CLOSED=4` |
| `PBClientAccessRightsType` | `UNSPECIFIED=0`, `FULL_ACCESS=1`, `CLOSE_ONLY=2`, `TRADING_DISABLED=3`, `LOGIN_DISABLED=4`, `LOCKED_CLOSE_ONLY=5` |
| `PBAccountInfoDeleted.reason` | `ACCOUNT_DELETED=1`, `RIGHTS_REVOKED=2`, `ACCOUNT_INTERNAL_ERROR=3` |
| `PBHistoryOperationTypeExternal` | `DEPOSIT=0`, `WITHDRAWAL=1`, `CREDIT_IN=2`, `CREDIT_OUT=3`, `AGENT_COMMISSION=4`, `COMMISSIONS=5`, `SWAPS=6`, `OTHER=7`, `CLOSED_POSITION=8` |
| ledger `additionalType` | `NONE, NEGATIVE_BALANCE_WITHDRAW, CORRECTION, REVENUE_SHARE, INVOICE_PAYMENT, MINIMUM_MONTHLY, AGENT_COMMISSION_LEDGER, NEGATIVE_BALANCE_CORRECTION, SETTLEMENT, INACTIVITY_FEE, BONUS_IN_OUT, STORAGE_FEE, M2P, BANK, CRYPTO, DEPOSIT_CORRECTION, WITHDRAW_CORRECTION, SWAP_CORRECTION, COMMISSION_CORRECTION, AGENT_FEE_CORRECTION, MINIMUM_MONTHLY_FEE_CORRECTION, REVENUE_SHARE_CORRECTION, CPA, DEPOSIT_BONUS, CASHBACK, IB_COMMISSION, INTERNAL_TRANSFER, NORIA_PAYMENT, UNKNOWN_LEDGER` |
| `PBSymbolType` | `UNKNOWN=0`, `FOREX=1`, `CFD=2`, `FOREXCFD=3` |
| `AccountInChallengeStatus` (prop gRPC) | `ACTIVE_PARTICIPATING_IN_CHALLENGE=0`, `ACTIVE_FUNDED=1`, `CREATED_NOT_YET_PAID_CHALLENGE_FEE=2`, `LOCKED_FAILED_CHALLENGE=3`, `AWAITING_COMPETITION_START=4`, `AWAITING_COMPETITION_FEE_NOT_PAID=5`, `ACTIVE_COMPETITION=6`, `LOCKED_FINISHED_COMPETITION=7`, `LOCKED_FAILED_COMPETITION=8` |
| `AccountEvaluationStatus` (prop gRPC) | `MAX_LOSS_REACHED=0`, `MAX_DAILY_LOSS_REACHED=1`, `PROFIT_TARGET_REACHED_OPEN_TRADES=2`, `PROFIT_TARGET_REACHED_NO_OPEN_TRADES=3` |

Group/symbol config enums (`PBMarginCalculationType`, `PBSwapType`, `PBCommissionType`,
`PBStopoutAndMarginCallType`, `PBHedgeMarginCalculationType`) appear in `GroupServiceExternal` /
`SymbolsServiceExternal` streams — see the generated proto for exact members.
