# Changelog

## Unreleased — bug sweep and stay price estimator

### Security
- The dev server (`frontend/server.js`) served any file on disk through `..` paths (for example `/../../../../Windows/win.ini`); paths are now confined to the built app.
- The rate limiter trusted client-supplied `X-Forwarded-For`, so any client could bypass it by changing the header; forwarding headers are now ignored unless `RATE_LIMIT_TRUST_FORWARDED_HEADERS=true`.
- The H2 console was reachable on the Docker (prod) API; the new `application-prod.properties` disables it and SQL logging.

### Fixed
- In Docker every browser request reached the API from the nginx container's address, so all users shared one 100 req/min bucket; nginx now sets `X-Real-IP`.
- AI service: live data with enough rows but under 8 weeks of history made every AI endpoint fail with a 500; it now falls back to demo data, and with `DATA_SOURCE=api` returns a clear 422.
- AI service: replaced pandas `weekday` accessors that are deprecated for removal.
- AI Insights page would show `[object Object]` for AI-service validation errors (FastAPI returns them as a list); they now read as messages.

### Added
- Stay price estimator: gradient-boosted quantile regression that quotes a nightly rate and 80% range (`GET /api/ai/rate-model`, `POST /api/ai/rate-quote`) with a form on the AI Insights page.

## Stay Pulse rename and hardening

### Renamed
- Project is now **Stay Pulse** (previously "Hotel Revenue Analytics").
- Java base package `com.mohana.hotelanalytics` -> `com.mohana.staypulse`; application class is `StayPulseApplication`.
- Maven artifact `stay-pulse-api`; Angular project `stay-pulse-frontend`; compose project `stay-pulse`.

### Fixed
- Frontend production build failed: `OperationalMetricsResponse` was not imported in the analytics page.
- Frontend Docker image copied from a dist folder that did not exist.
- `/api/bookings/paged` accepted arbitrary sort fields and unbounded page sizes.
- `/api/analytics/top-hotels` accepted unbounded `limit` values.
- Rate limiter window rollover was racy and tracked clients were never evicted.
- CSV export did not neutralise spreadsheet formulas in free-text fields.
- Blank hotel lookups no longer throw.
- Documentation links pointed at machine-specific `file:///` paths.

### Added
- `ConstraintViolationException` handling and validation of `page` / `size` on the paged bookings endpoint.
- Graceful shutdown, response compression, liveness/readiness probes and a non-root Docker image with a `HEALTHCHECK`.
- Additional unit, web-layer and rate-limiter tests, Javadoc for the service contracts, LICENSE and CONTRIBUTING guide.
