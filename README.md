# Match-Trader CRM-API — Integration Kit

A complete, ready-to-use toolkit for integrating with the **Match-Trader CRM-API** (the
Broker-API CRM layer) over **REST** and **gRPC**. It ships a zero-dependency Python client, a
one-command connectivity check, language snippets, example payloads, an idempotent webhook
receiver, and concise reference documentation covering every part of the API.

**Version 1.0.0**  ·  REST + gRPC  ·  Python 3.8+  ·  Zero runtime dependencies  ·  MIT

---

## What you can do with it

- **Accounts & trading accounts** — create and update accounts, open trading accounts from
  offers, change password and leverage, manage leads, read timeline events.
- **Payments** — list payment gateways, make manual deposits and withdrawals, credit in/out,
  and read deposit/withdrawal history with full status tracking.
- **Trading** — open/close/edit positions and orders; pull open & closed positions, order
  history, ledgers and balance snapshots (single account or in bulk by logins/groups).
- **Prop Trading (v2)** — challenges, competitions, evaluations, add-ons and snapshots. Prop
  accounts are created and managed through the `v2/prop/*` endpoints (`POST /v2/prop/prop-accounts`,
  with `instantlyActive` for already-paid accounts), **not** the offers flow (offers create forex
  accounts). See `references/prop.md`.
- **Prediction Market** — browse bets and outcomes; trade the backing YES/NO instruments.
- **Real-time data** — gRPC streams for equity, quotations, positions, orders, ledgers,
  trading events and CRM events; plus webhooks for CRM/payment events.
- **SSO** — generate One-Time-Token login links into the trading platform.

The full surface is **104 REST endpoints** plus the gRPC streaming services — all catalogued in
`references/`.

## Requirements

- Python **3.8+** for the helper scripts. **No third-party packages** are required for REST
  (standard library only). gRPC streaming additionally needs `grpcio` and the `.proto` files
  (see `references/grpc-streaming.md`).
- A CRM-API key for your environment (sandbox or production).

## Quick start

```bash
# 1) Configure credentials
cp .local.md.example .local.md          # then set apiKey (and baseURL) inside

# 2) Verify connectivity + authentication (defaults to the sandbox)
python scripts/smoke_test.py

# 3) Make calls
python scripts/crm_api.py GET v1/offers
```

```python
from scripts.crm_api import CrmApiClient

client = CrmApiClient()                  # sandbox + token from .local.md
offers = client.get("v1/offers")
for account in client.iter_items("v1/accounts", params={"accountType": "ALL"}):
    ...
```

## Project structure

```
SKILL.md                       Overview: environments, auth, common pitfalls, API map
README.md                      This file
LICENSE                        MIT
CHANGELOG.md                   Release notes
.local.md.example              Credential template (copy to .local.md; never commit)
references/
  environments.md              Base URLs, gRPC port, partnerID, rate limits, time format
  authentication.md            Bearer token, API ACCESS rights, OTT permission
  endpoints.md                 Full 104-endpoint REST inventory (method + path + params)
  accounts.md                  Accounts & trading accounts; offer→group; lead vs client
  payments.md                  Gateways, deposits/withdrawals, credit, status lifecycle
  trading.md                   Positions, orders, trading-data, ledgers
  prop.md                      Prop Trading v2: challenges, competitions, evaluations
  prediction-market.md         Bets, outcomes, PRED instruments
  grpc-streaming.md            Streaming services, heartbeats, reco
