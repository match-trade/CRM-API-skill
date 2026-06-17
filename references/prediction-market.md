# Prediction Market

A dedicated trading module: clients speculate on binary real-world outcomes (politics, sport,
economics) by trading **YES**/**NO** instruments.

## Model

- Each event is a **Bet**. A Bet has one or more **Outcomes**.
- Each Outcome is backed by a pair of native **`PRED`-type** instruments in the trading engine —
  one for **YES**, one for **NO**.
- Prices move in **0…1**, reflecting the implied probability of that outcome.
- A dedicated **API permission** is required to access Prediction Market endpoints (enable it on
  the key in CRM Back Office → API Access).

## Endpoints (read/data)

| Call | Use |
|---|---|
| `GET /v1/bets` | browse available events (bets) |
| `GET /v1/bets/{uuid}` | one bet's detail |
| `GET /v1/bets/{uuid}/outcomes` | outcomes for a bet + the YES/NO `PRED` instruments backing each |

## Trading prediction outcomes

These endpoints are **data only**. To actually take a position, **trade the YES/NO `PRED`
instrument** with the standard trading endpoints (`POST /v1/trading-accounts/positions/open` with
the resolved instrument symbol, `orderSide` BUY/SELL) — see `trading.md`. Resolve the instrument
for an outcome via `GET /v1/bets/{uuid}/outcomes` first.
