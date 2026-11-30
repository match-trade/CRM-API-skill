# Trading — positions, orders, trading-data

All trading actions identify a trading account by **`systemUuid` + `login`**. Volumes/prices are
numbers; respect the symbol's precision and the account `currencyPrecision`. Server time is UTC.

## Positions (act on one trading account)

| Call | Body essentials |
|---|---|
| `POST /v1/trading-accounts/positions/open` | `systemUuid, login, instrument, orderSide(BUY\|SELL), volume`; optional `slPrice, tpPrice` |
| `POST /v1/trading-accounts/positions/close` | `systemUuid, login, positionId` |
| `POST /v1/trading-accounts/positions/close-partially` | + `volume` to close |
| `POST /v1/trading-accounts/positions/close-all` | close every open position for the account |
| `POST /v1/trading-accounts/positions/edit` | edit SL/TP of a position |
| `POST /v1/trading-accounts/positions/reopen` | reopen a position |

Open/close responses report an outcome status (e.g. `OK` / `REJECTED`); on reject, read the reason
(insufficient margin, market closed, `access` not `FULL`, etc.).

## Orders (pending orders)

| Call | Notes |
|---|---|
| `POST /v1/trading-accounts/pending-order/create` | `type` = `LIMIT` \| `STOP`, `side` = `BUY`\|`SELL`, price, volume |
| `DELETE /v1/trading-accounts/pending-order/cancel` | cancel a pending order |
| `POST /v1/trading-accounts/correction-order/create` | booking/correction order |

## Trading data (read; filter by logins or groups)

Two shapes per dataset: a simple **GET** (single account / current) and a **POST**
`*-by-logins-or-groups` / `*-by-ids` (bulk — counts against the **200/min** bulk limit).

| Dataset | GET | POST (bulk) |
|---|---|---|
| Active orders | `GET /v1/trading-accounts/trading-data/active-orders` | `POST …/active-orders-by-ids` |
| Open positions | `GET …/open-positions` | `POST …/open-positions` and `POST …/open-positions-by-ids` |
| Closed positions | `GET …/closed-positions` | `POST …/closed-positions` and `POST …/closed-positions-by-ids` |
| Order history | — | `POST …/order-history`, `POST …/order-history-by-ids` |
| Ledgers | `GET …/ledgers` | `POST …/ledgers` |
| Balance snapshots | — | `POST …/balance-snapshots` |

Common POST body fields: `systemUuid`, `logins:[...]`, `groups:[...]`, `from`, `to`,
`includeLocked`, `includeBlocked`, `limit`. Send only what you need; **omit empty fields** rather
than sending `""`/`null`.

### Ledgers — `POST /v1/trading-accounts/trading-data/ledgers`

```json
{ "systemUuid":"...", "types":["DEPOSIT","WITHDRAWAL"],
  "logins":["123","456"], "groups":["testUSD"], "from":"", "to":"", "limit":null }
```
`types` ∈ `DEPOSIT, WITHDRAWAL, CREDIT_IN, CREDIT_OUT, AGENT_COMMISSION` (REST). The richer gRPC
ledger stream exposes more operation types and ~28 `additionalType` values (corrections, fees,
bonuses…) — see `grpc-streaming.md` / `enums.md`.

Single account: `GET /v1/trading-accounts/trading-data/ledgers?systemUuid=&login=&types=DEPOSIT&types=WITHDRAWAL`
(`types` required — an array, sent as a repeated query param; optional `from`, `to`, `limit`,
`additionalTypes`). Docs-derived; the array encoding has not been checked against UAT. Returns
`{"operations":[{id, type, time, profit, comment, additionalType}]}`.

### Closed positions example

```json
{ "systemUuid":"...", "logins":["123"], "groups":["testUSD"],
  "from":"2026-01-01T00:00:00.000Z", "to":"2026-06-17T00:00:00.000Z",
  "includeLocked":false, "includeBlocked":false, "limit":100 }
```

## Group names — `GET /v1/group-names?systemUuid=...`

Returns the available group names for a system. **`systemUuid` is required** — calling it without
(or with an empty) `systemUuid` returns `400 "Required query parameter 'systemUuid' is not present."`
(confirmed against UAT). Obtain `systemUuid` from `GET /v1/offers`.

## Group details — `POST /v1/groups?systemUuid=...`

Body `{"names":["testUSD"]}`. Returns each group's `id`, `currency`, `currencyPrecision`,
`groupOwner` and a `symbols` map keyed by symbol name with per-group settings (`bidMarkup`,
`askMarkup`, `leverage`, `swapBuy`/`swapSell`/`swapType`, `freezeLevel`, `stopsLevel`,
`volumeMin`/`volumeMax`, `minCommission`, `fixedLeverage`, `rawLeverage`, `commissionType`,
`commissionPerMillion`). Groups are read-only here — they are created in the backend Admin.

## Symbols — `GET /v1/symbols?systemUuid=&group=`

Both `systemUuid` and `group` are required; optional `symbols=EURUSD,BTCUSD` (comma-separated)
narrows the result. Returns `{"effectiveInstruments":[...]}` — the instrument as seen by that
group: `symbol`, `alias`, `type`, `baseCurrency`/`quoteCurrency`, `pricePrecision`,
`volumePrecision`, `volumeMin`/`volumeStep`/`volumeMax`, `contractSize`, `leverage`,
`isFixedLeverage`, swaps, markups, `freezeLevel`/`stopsLevel`, `tradingHours[]`,
`isSessionOpen`, `terminationType` (`EXPIRATION`/`ROLLOVER`) and `terminationDate`. Use it to get
volume steps and precision right before opening positions.

## Candles — `GET /v1/candles`

Query (all required): `systemUuid`, `symbol`, `interval`, `from`, `to`. Returns
`{symbol, interval, candles:[{time, open, high, low, close}]}`; `time` is the candle start timestamp.

## Reading market data / live trading state

For live quotes, equity, position/order updates and trading events (stop-out, margin call, TP/SL,
order activation) use the **gRPC streams**, not REST polling. See `grpc-streaming.md`.
