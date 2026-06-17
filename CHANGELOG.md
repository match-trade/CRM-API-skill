# Changelog

All notable changes to the Match-Trader CRM-API Integration Kit are documented here.
This project adheres to [Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-06-17

Initial release.

### Added
- Python client (`scripts/crm_api.py`, `CrmApiClient`) — zero-dependency (stdlib only):
  Bearer authentication, automatic JSON `Content-Type`, RFC-7807 `problem+json` error
  parsing, HTML-vs-JSON error discrimination, Spring page pagination helpers, and
  retry-with-backoff on `429`/`5xx`.
- Connectivity & authentication smoke test (`scripts/smoke_test.py`).
- gRPC streaming quickstart template (`scripts/grpc_quickstart.py`).
- Reference documentation: environments, authentication, full 80-endpoint REST inventory,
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
