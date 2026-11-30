# Accounts & Trading Accounts

## Model

- **Account** = the user/person (email, personal details, KYC, lead/CRM data).
- **Trading Account** = an account that can trade; identified by **`login`** and a `systemUuid`.
  One Account can have **many** Trading Accounts. Some actions target the Account, others a
  Trading Account.
- **Lead vs Client**: a user is a **Lead** by default and becomes a **Client** after the
  **first successful deposit** (conversion). `LEAD_ASSIGNMENT`, lead-statuses, lead source etc.
  hang off the Account.

## The offer → group rule (read this before creating anything)

You cannot set currency/leverage/demo-or-real on the request. Those come from the **Offer**, which
maps to a backend **group**. So the flow is always:

1. `GET /v1/offers` → pick an offer. Capture `offerUuid`, and from it `system.uuid` (**systemUuid**),
   `branch.uuid`, `operation.uuid`, `groupName`, `currency`, `demo`.
2. Create the account/trading account **with that `offerUuid`**.

Offers/branches/roles are **read-only** via API (created in the CRM). You can't create or edit them here.

This offer-based flow creates **forex / regular trading accounts**. Prop accounts are different:
they are created and managed through the prop endpoints, not offers — creating an account from an
offer won't enrol anyone in a challenge or register in the prop system (no `propAccountUuid`). To
create a prop account, use `POST /v2/prop/prop-accounts`. See `prop.md`
("Prop accounts vs forex accounts").

## Create account — `POST /v1/accounts`

Creates a **user account**; if you include `offerUuid`, it **also** creates a trading account under
that offer. Without `offerUuid`, only the user account is created.

Required: `email`, `password`, `personalDetails.firstname`, `personalDetails.lastname`.
Password is encrypted immediately — neither you nor Match-Trade can read it afterward.

Key optional fields (omit anything you don't set — do **not** send `null`/`""`):

| Field | Notes |
|---|---|
| `offerUuid` (uuid) | create a trading account too; currency/leverage/type come from it |
| `clientType` | `RETAIL` (default) \| `PROFESSIONAL` \| `EXPERIENCED` |
| `createAsDepositedAccount` (bool) | mark as already-deposited (treat as Client) |
| `personalDetails.{dateOfBirth,citizenship,language,maritalStatus,taxIdentificationNumber}` | `dateOfBirth` format `date` (`1990-01-15`) |
| `personalDetails.passport.{number,country}` | |
| `contactDetails.{phoneNumber,alternativePhoneNumber,faxNumber}` | |
| `contactDetails.toContact.{toContactDate,alreadyContacted}` | if you send `toContact`, `alreadyContacted` is required |
| `addressDetails.{country,state,city,postCode,address}` | |
| `bankingDetails.{bankName,bankAccount,bankSwiftCode,bankAddress,accountName}` | |
| `accountConfiguration.{branchUuid,roleUuid,accountManagerUuid,ibParentTradingAccountUuid}` | assign branch/role; for external integration assign the **User** role |
| `accountConfiguration.crmUserScope.{branchScope[],managerPools[]}` | arrays must be unique |
| `leadDetails.{statusUuid,source,providerUuid,becomeActiveClientTime}` | **note:** create uses `statusUuid`; the update endpoint uses `leadStatusUuid` |

Response: the created account object — `uuid`, `email`, `verificationStatus`
(`NEW`/`VERIFIED`/`PENDING_VERIFICATION`/`UNVERIFIED`/`REJECTED`/`BLOCKED`), `type`, `created`,
`updated`, and the nested detail objects. Example body: `assets/example_create_account.json`.

> **Edge case (verified-ish from support):** Create account does **not** reliably reject a
> duplicate email — you may get `200` and a new `uuid` even if the email already exists. **Check
> first** with `GET /v1/accounts/by-email/{email}` and treat "exists" as your dedupe.

## Create a trading account under an existing account

`POST /v1/accounts/{accountUuid}/trading-accounts` with `{ "offerUuid": "..." }` → creates one more
trading account (group) for that user.

## Read accounts

| Call | Use |
|---|---|
| `GET /v1/accounts/by-email/{email}` | look up by email (existence check) |
| `GET /v1/accounts/by-uuid/{accountUuid}` | full account by UUID |
| `GET /v1/accounts?query=&page=&size=&sort=&from=&to=&accountType=ALL` | paginated list (Spring `content` envelope); `accountType` e.g. `ALL` |
| `GET /v1/accounts/{accountUuid}/timeline-events?type=` | CRM timeline (see below) |
| `GET /v1/trading-account?systemUuid=&login=` | one trading account: balance, equity, leverage, access, financeInfo |
| `POST /v1/trading-accounts` | retrieve many by `systemUuid`/`groups[]`/`logins[]` (+ include locked/blocked) |
| `GET /v1/trading-accounts?query=&page=&size=&sort=&from=&to=` | list trading accounts for an account/email |
| `POST /v1/accounts/account-managers` | resolve account managers |

`GET /v1/trading-account` returns `financeInfo` = `{balance, equity, profit, netProfit, margin,
freeMargin, marginLevel, credit, currency, currencyPrecision}`. **Equity = Balance + Credit.**
Credit is non-withdrawable bonus funds and can let balance go negative.

## Update

| Call | Use |
|---|---|
| `PATCH /v1/accounts/{accountUuid}` | update account fields (incl. **email**, lead status via `leadStatusUuid`, personal/contact/address/banking) |
| `PATCH /v1/trading-account?systemUuid=&login=` | update trading account: `offerUuid` (**move to another offer/group**), `commissionUuid`, `access`, `leverage` |
| `PUT /v1/trading-account/leverage?systemUuid=&login=` | change leverage; body `{"leverage":"100"}`; returns **204** |
| `POST /v1/change-password` | set a trader's password (server-encrypts); returns **204** |
| `POST /v1/accounts/bulk-delete` | delete multiple accounts |
| `POST /v1/trading-accounts/bulk-delete` | delete multiple trading accounts: `{systemUuid, logins[]}` → `{errorDetails[]}` |

**Trading-account bulk delete is soft.** It removes the accounts from the CRM and platform only;
they stay in the Manager and can be restored. Accounts that can't be deleted (e.g. IB / SUB IB with
existing IB relationships) are skipped and reported in `errorDetails` — check it, a `200` does not
mean every login was removed.

`access` enum: `FULL` · `CLOSE_ONLY` · `TRADING_DISABLED` · `TRADING_AND_LOGIN_DISABLED`.

**Transfer an account to another group** = change its offer: `PATCH /v1/trading-account?...` with
`{"offerUuid":"<new offer>"}`.

## Timeline events — `GET /v1/accounts/{accountUuid}/timeline-events`

Returns `{"timelineEvents":[{event, details, createdBy, created}]}`. `event` is one of
(see `enums.md`): `VOIP_CALL, NOTE, TASK_CALL, TASK, LEAD_ASSIGNMENT, FAILED_DEPOSIT,
SUCCESSFUL_DEPOSIT, WITHDRAWAL_TO_CONFIRM, STOP_LOSS, TAKE_PROFIT, ORDER_ACTIVATION, STOP_OUT,
MARGIN_CALL, LOGIN`. `createdBy` may be `null`. Filter with `?type=`.

## Notes, tasks, lead statuses, notifications (CRM)

- `POST /v1/note` — `{accountUuid, type, content}`; `type` = `NOTE` \| `CALL`.
- `POST /v1/task` — `{accountUuid, type, startDate, status, accountManagerUuid, comment}`;
  `type` = `TASK` \| `CALL_ASSIGNMENT`; `status` = `TO_DO` \| `IN_PROGRESS` \| `DONE`.
- `POST /v1/lead-statuses` — list configurable lead statuses (names are broker-specific, e.g.
  "New contact" → `NEW_CONTACT`, "Hot" → `READY_TO_DEPOSIT`); discover per system, don't hardcode.
- `POST /v1/user-notifications` — inbox message: `{subject(<=255), content(<=120000, HTML ok),
  accountUuids[]}`.

## Roles and IB (Introducing Broker)

Roles (`GET /v1/roles`, read-only) for end clients: **`USER`** (standard trader — use this for
external integrations), **`IB`** / **`SUB_IB`** (Introducing Broker; set automatically when a user
becomes an IB) and **`GUEST`** (token-only, read-only investor access). Back-office roles (`ADMIN`,
custom roles from Roles Management) scope what a CRM user — and therefore its API key — can do.

IB is a separate CRM module that must be enabled by Match-Trade first. Through the API you can only:

- create an IB / sub-IB — `POST /v1/accounts` with `accountConfiguration.roleUuid` set to the
  `IB` or `SUB_IB` role's UUID from `GET /v1/roles` (the API takes the UUID, not the role name);
- attach a new client to an existing IB — `accountConfiguration.ibParentTradingAccountUuid` on
  `POST /v1/accounts`;
- set or change a trading account's commission plan — `commissionUuid` on `PATCH /v1/trading-account`;
- read accrued IB commissions — ledgers with type `AGENT_COMMISSION`.

The partner tree and commission plans (tiers, splits) are configured in the CRM and are not exposed
through the API.
