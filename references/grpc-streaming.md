# gRPC streaming

The CRM-API exposes **server-streaming** gRPC services for live data: the client sends one request,
the server pushes a stream of typed responses until the call ends. Use gRPC instead of polling REST
for equity/quotes/position/order/ledger/event feeds.

## Connection

- Host: `grpc-broker-api-demo.match-trader.com` (sandbox), broker-specific in prod. Default port **8083**.
- **TLS**: use a secure channel for public hosts; insecure only for internal/private hosts.
- **Auth**: pass `("authorization", "Bearer <apiKey>")` as **metadata** on each call (same token as REST).
- You need the `.proto` files to generate stubs — request them from Match-Trade (the docs embed the
  proto definitions; the server also caches a copy). `scripts/grpc_quickstart.py` is a language-agnostic
  template for channel + metadata + heartbeat handling.

```python
import grpc
channel = grpc.secure_channel("grpc-broker-api-demo.match-trader.com:8083",
                              grpc.ssl_channel_credentials())
metadata = [("authorization", "Bearer <apiKey>")]
stub = SomeServiceExternalStub(channel)
for msg in stub.someStream(request, metadata=metadata):
    if msg.HasField("heartbeat"):   # ignore keepalives
        continue
    handle(msg)
```

## Heartbeats, keepalive, disconnects

- Every stream emits **heartbeat** messages (`heartbeat=true` in the `oneof`) every few seconds to
  stop proxies (CloudFlare/nginx) closing idle connections. **Ignore them**; don't treat as data.
- Ping/keepalive cadence: Broker streams ~**30 s**, Prop streams ~**50 s** (configurable).
- **There is no cursor/offset/resume.** A stream replays from connection time forward — on
  reconnect you do **not** get a backfill of what you missed. If you need gap-free history, combine
  the stream with a REST read (e.g. trading-data) to reconcile after reconnect.
- The server may **deliberately close** a stream if it detects inconsistent state (e.g. an
  unmapped prop status) to avoid sending corrupt data. Reconnect with backoff.
- Account/group updates send **only changed fields** (`PBAccountInfoUpdated` carries `prev`/`current`),
  not full snapshots.

## Broker services (`com.matchtrade.broker_api.grpc`)

| Service | RPC (server-streaming) | Streams |
|---|---|---|
| `AccountInfoServiceExternal` | `getAccountInfoChangedStream` | account create/update/delete (changed fields); `PBAccountInfoDeleted.reason`: ACCOUNT_DELETED, RIGHTS_REVOKED, ACCOUNT_INTERNAL_ERROR |
| `PositionsServiceExternal` | `getClientPositionsStream`, `getOpenPositionsStreamByGroupsOrLogins` | open positions per client / by groups+logins; update types NEW, UPDATE, CLOSED, PROFIT_CHANGE, PARTIALLY_CLOSED |
| `LedgerServiceExternal` | `getLedgersStreamByLogin`, `getLedgersStreamByGroupsOrLogins` | ledger entries; filter by `historyOperationType` + `additionalType` |
| `OrderServiceExternal` | `getOrdersUpdateStreamByGroupsOrLogins` | pending orders; type UNTYPE/LIMIT/STOP, side BUY/SELL |
| `QuotationsServiceExternal` | `getQuotationsWithMarkupStream` | live bid/ask with markups; `throttlingMs`, `smartThrottling`, optional `group` |
| `GroupServiceExternal` | `getGroupChangesStream` | group config changes/deletions (leverage, swaps, commissions, symbols…) |
| `TradingEventsServiceExternal` | `getTradingEventsStream` | margin call, stop-out, take-profit, stop-loss, order-activation events |
| `SymbolsServiceExternal` | `getSymbolsChangedStream` | symbol create/update/delete (trading hours, precision, swaps, contract size) |
| `EquityServiceExternal` | `getClientEquityStream` | live `login, equity, balance, credit`; default 1000 ms interval |

Typical request fields: `systemUuid`, `logins:[...]`, `groups:[...]`, `includeBlocked`,
`includeLocked` (varies per RPC).

### CRM event streams

CRM timeline/payment events are also delivered as gRPC streams (subscribe by account emails,
account UUIDs, or branch UUIDs): deposit, withdrawal, login, note, task, and manager-assignment
streams (e.g. `getDepositEventsStream`, `getWithdrawalEventsStream`, `getLoginEventsStream`,
`getNoteEventsStream`, `getTaskEventsStream`, `getManagerAssignmentEventsStream`), plus a timeline
service (`PBTimelineServiceExternal`). For deposit tracking, the ledger/deposit streams are the
recommended low-latency path.

## Prop services (`com.matchtrade.broker_api.prop_grpc`)

> These streams carry prop-system events and apply only to prop accounts (the prop side of the API,
> not the forex/offers side). See `prop.md`.

Prop RPCs take `google.protobuf.Empty` (no parameters):

| Service | RPCs |
|---|---|
| `PropAccountExternalStreamService` | `GetPropAccountsCreated`, `GetPropAccountTargetsUpdates`, `GetPropAccountStatusUpdates`, `GetPropAccountMaxLossUpdates` |
| `PropEvaluationExternalStreamService` | `GetPropEvaluationRequests`, `GetPropAccountEvaluationStatusUpdates` |

## EquityServiceExternal — resource warning

The equity stream is heavy. Best practice: **one group per stream connection** (a group can hold up
to ~10,000 accounts); don't subscribe to everything at once; the 1000 ms interval can be lowered but
do so with care (memory/CPU/stability). `includeStateHistory` is opt-in.

## gRPC error model (status codes)

| Code | Typical message | Cause → action |
|---|---|---|
| `UNAUTHENTICATED` | "Invalid or expired token" | bad/missing/revoked token or missing metadata → fix token (no retry value). Doesn't count toward connection limit. |
| `PERMISSION_DENIED` | "You don't have access to the following groups/logins" / "required permissions" | key lacks scope/permission → grant API ACCESS right or correct group scope. |
| `INVALID_ARGUMENT` | "Client ID … is unknown" / "Unknown group" | bad/unknown id/symbol/filter → fix request. |
| `RESOURCE_EXHAUSTED` | "Grpc connection limit exceeded" | too many parallel streams for that token+permission (≈200 default) → close stale streams (graceful shutdown!), then retry. |
| `UNAVAILABLE` | "Service unavailable" | transient (restart/failover/Redis) → retry with exponential backoff. |
| `UNKNOWN` | "Unsupported stub type" / internal | stub mismatch (Kotlin vs Java), unmapped status → align stub versions; handle gracefully. |

Connection management matters: every long-lived microservice using the same token adds to the
shared connection limit. Always shut streams down gracefully so you don't leak slots and trip
`RESOURCE_EXHAUSTED`.
