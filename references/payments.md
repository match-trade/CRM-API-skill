# Payments — gateways, deposits, withdrawals, credit

## Payment gateways — `GET /v1/payment-gateways`

Returns `{"paymentGateways":[ … ]}` (named wrapper, **not** paginated). Each gateway:

```
uuid, name, method,                       # method: MANUAL | (PSP types)
supportedOperationTypes:{deposits, withdrawals},
paymentSettings:{ currency, feesConfig:{ feeType: NONE|TIERED|...,
        tierFeeLevels:[{amountFrom, amountTo, depositFee, withdrawalFee, uuid}],
        processingFee, depositFee, withdrawalFee } },
processingSettings:{ autoDeposits, autoWithdrawals,
        depositVerificationRequired, withdrawalVerificationRequired, verificationRequired }
```

Important rules:
- For API-driven manual booking, use a gateway with **`method: "MANUAL"`** (the sandbox has one
  literally named "Manual deposit").
- **The gateway currency must match the trading-account currency.** A USD account needs a USD
  gateway. Depositing/withdrawing in a different currency than the account is **not supported** in
  current logic. If no gateway exists for a currency, it must be configured in the CRM first.
- Gateways are pre-configured in the CRM; you cannot create them via API.

## Manual deposit — `POST /v1/deposits/manual`

Adds funds to a trading account. Requires the CRM user (key) to have a payments/Admin right.

```json
{ "systemUuid":"...", "login":"...", "paymentGatewayUuid":"...", "amount":150, "comment":"..." }
```
- `systemUuid`, `login`, `paymentGatewayUuid`, `amount` required; `comment` optional.
- `amount` is a number, `minimum: 0`.
Response: `{ uuid, created, status, transactionInfo:{ amount, netAmount, currency } }`.
Example: `assets/example_manual_deposit.json`.

## Manual withdrawal — `POST /v1/withdrawals/manual`

Same shape as manual deposit (`systemUuid, login, paymentGatewayUuid, amount, comment`). Returns the
withdrawal object with `status` + `transactionInfo`.

## Credit — `POST /v1/credit/in` and `POST /v1/credit/out`

Add/remove **credit** (non-withdrawable bonus funds). Both return **`204 No Content`** on success.
Remember **Equity = Balance + Credit**; credit can keep an account solvent at negative balance.

## List deposits / withdrawals

`GET /v1/deposits` and `GET /v1/withdrawals` — paginated (Spring `content` envelope).
Query: `page, size, sort` (default `created,desc`), `from`, `to`, `query`.
Each item carries `accountInfo` (account + `tradingAccount{uuid,login}` + `accountManager`),
`paymentRequestInfo`/`financialDetails` (`status, amount, netAmount, currency`),
`paymentGatewayDetails`, and `additionalInfo` (`walletAddress, reference, paymentId`).

## Deposit / withdrawal status lifecycle

`NEW → AWAITING_CONFIRMATION → PROCESSING → PROCESSING_PAYMENT → BOOKED → DONE`, with terminal
failure/abort states. Full set:

| Status | Meaning |
|---|---|
| `NEW` | created |
| `AWAITING_CONFIRMATION` | needs (admin/user) confirmation |
| `PROCESSING` / `PROCESSING_PAYMENT` | in progress (internal / at PSP) |
| `BOOKED` | funds booked to the account |
| `DONE` | fully complete |
| `FULLY_PAID` | (Fixed-Amount-Book) exact/over the declared crypto amount paid — equivalent to DONE |
| `PARTIALLY_PAID` | (Fixed-Amount-Book) less than declared was sent; final-but-incomplete |
| `REJECTED` | rejected (e.g. manual admin rejection) |
| `FAILED` | failed **inside the broker system** (validation, timeout, internal error, manual cancel) |
| `FAILED_PAYMENT` | failed **at the PSP / payment-gateway** (declined, gateway error) |
| `CANCELLED_BY_USER` | user cancelled |

**`FAILED` vs `FAILED_PAYMENT`** is the most-asked distinction: `FAILED` = broker-side logic;
`FAILED_PAYMENT` = the payment provider. **Fixed Amount Book** (crypto, prop challenge fees) freezes
an FX rate for ~5 min, allows one open fixed-amount tx per trading account, and tracks a "declared
amount" → hence `FULLY_PAID` / `PARTIALLY_PAID`.

## Tracking deposits/withdrawals in near-real-time

For monitoring, prefer **CRM-event streams** over polling: the gRPC **deposit/withdrawal ledger
streams** (`getDepositEventsStream`, `getWithdrawalEventsStream`, `getLedgersStream*`) or
**webhooks**. See `grpc-streaming.md` and `webhooks-and-events.md`.
