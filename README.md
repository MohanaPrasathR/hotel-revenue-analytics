# 🏨 StayPulse: Hotel Revenue Intelligence Platform

> Formerly *Hotel Revenue Analytics Dashboard*. Spring Boot + Angular analytics, now with a Python
> machine-learning service for forecasting, anomaly detection, cancellation risk and rate recommendations.

## ✨ New: AI Insights

| Feature | Model | Where |
| --- | --- | --- |
| 30-day revenue forecast (MAPE ~2.6% in a 28-day backtest on demo data) | Holt-Winters + booking-pickup blend | `ai-service/app/models.py` |
| Stay price estimate with a likely range (holdout error ~5.8% vs 6.9% for a simple median) | Gradient-boosted quantile regression | `/api/ai/rate-quote` |
| Guest segmentation with revenue share and a suggested action per segment | K-Means, cluster count chosen by silhouette score | `/api/ai/segments` |
| Unusual-booking detection with plain-English reasons | Isolation Forest + robust z-score + room-capacity rules | `/api/ai/anomalies` |
| Cancellation risk and expected revenue at risk | Random Forest classifier | `/api/ai/cancellation-risk` |
| Recommended nightly rates for 14 days | Demand index from forecast | `/api/ai/pricing` |
| "Ask your data" assistant | Rule engine, optional LLM grounded in computed metrics | `/api/ai/ask` |

Run everything with `docker compose up --build` and open http://localhost:4200/ai-insights,
or see [`ai-service/README.md`](ai-service/README.md) to run the AI service on its own.

---


> **Enterprise Full-Stack Hotel Revenue Management & Financial Intelligence Platform**  
> Engineered by **Mohana Prasath R** for scalable hospitality revenue analytics.

---

## 📑 Table of Contents
1. [Business Problem Statement](#1-business-problem-statement)
2. [Technology Stack](#2-technology-stack)
3. [Architecture & System Design](#3-architecture--system-design)
4. [Prerequisites](#4-prerequisites)
5. [Quick Start & Setup Instructions](#5-quick-start--setup-instructions)
6. [Database Setup & Sample Data Seeder](#6-database-setup--sample-data-seeder)
7. [5-Minute Demonstration Script (Ideas Company Presentation)](#7-5-minute-demonstration-script-ideas-company-presentation)
8. [Automated Testing & Quality Assurance](#8-automated-testing--quality-assurance)
9. [Input Validation & Error Handling](#9-input-validation--error-handling)
10. [REST API Endpoint Catalog](#10-rest-api-endpoint-catalog)
11. [Completed Features & Remaining Limitations Checklist](#11-completed-features--remaining-limitations-checklist)

---

## 1. Business Problem Statement

### The Industry Challenge
Modern hotel revenue managers, asset managers, and property directors face significant friction in maximizing operational yield:
- **Fragmented Data Silos:** Reservation data is typically scattered across disparate Property Management Systems (PMS) and online travel agencies (OTAs).
- **Delayed Financial Visibility:** Month-end financial reconciliations cause a 2-4 week lag in understanding realized revenue vs unearned revenue.
- **Unmeasured Cancellation Impact:** High cancellation rates distort occupancy projections without transparent net-gross revenue adjustments.
- **Manual Spreadsheet Inefficiencies:** Manual computation of **Average Daily Rate (ADR)** and **Revenue Per Available Room (RevPAR)** introduces human error and slows down pricing decisions.

### The Engineered Solution
The **Stay Pulse Platform** bridges operational booking workflows with instant financial intelligence:
- Executes **sub-second analytical JPQL aggregations** directly in the relational database engine.
- Excludes cancelled reservations automatically from gross earnings calculations.
- Computes **occupancy percentage rates** and **ADR** in real-time.
- Visualizes time-series monthly revenue trends and property rankings in a responsive executive dashboard.

---

## 2. Technology Stack

| Layer | Technologies Used | Key Purpose |
| :--- | :--- | :--- |
| **Frontend Framework** | **Angular 19** & **TypeScript 5.7** | Standalone Component Architecture, reactive state, typed services |
| **Frontend Styling** | **Vanilla CSS & Glassmorphism** | Modern dark palette (`#070A10`), Plus Jakarta Sans & JetBrains Mono typography |
| **Data Visualizations** | **Chart.js 4.4** | Time-series line chart with gradient curves & occupancy status donut graphs |
| **Backend Framework** | **Spring Boot 3.2.3** & **Java 22** | Enterprise REST Microservice, Spring Web, Spring Data JPA, Hibernate ORM |
| **Database & Persistence** | **H2 In-Memory** & **MySQL 8.0** | Relational storage, custom JPQL queries, automatic schema migrations |
| **API Contract & Docs** | **OpenAPI 3.0 / Swagger UI** | RFC-7807 global exception handling, interactive API testing sandbox |
| **Automated Testing** | **JUnit 5**, **Mockito**, **MockMvc** | 29 Automated unit/integration tests with 100% passing build |

---

## 3. Architecture & System Design

```
+---------------------------------------------------------------------------------+
|                         Angular 19 Frontend SPA (Port 4200)                     |
|  - Standalone Pages: /dashboard, /bookings, /analytics, /about                  |
|  - Reactive Services: BookingService, AnalyticsService (RxJS Observables)       |
|  - Toast Notification System (ToastService & ToastContainerComponent)          |
|  - Real-Time Visualizations: Chart.js Line, Donut & Bar Visualizers             |
|  - Node.js SPA Server with Transparent /api/* Reverse Proxy                     |
+----------------------------------------+----------------------------------------+
                                         | HTTP / JSON (CORS Enabled)
                                         v
+---------------------------------------------------------------------------------+
|                       Spring Boot 3.2.3 REST API (Port 8080)                   |
|  - Security & Throttling: SecurityHeadersFilter, RateLimiterFilter (100 req/m)  |
|  - Controllers: BookingController, AnalyticsController                          |
|  - Services: BookingService, AnalyticsService                                  |
|  - Cache Abstraction: Spring Cache with Invalidation on Mutation (@CacheEvict)  |
|  - Health & Metrics: StayPulseHealthIndicator, Micrometer Gauges/Counters  |
|  - Repositories: BookingRepository (Custom Analytical JPQL Aggregations)        |
|  - Validation: Jakarta Validation (@Valid, @DecimalMin, Date Bounds)            |
|  - Exception Handling: GlobalExceptionHandler (RFC-7807 Standard Error DTOs)    |
|  - Development Data Seeder: SampleDataLoader (Idempotent @Profile("!prod"))     |
+----------------------------------------+----------------------------------------+
                                         | JPA / Hibernate ORM
                                         v
+---------------------------------------------------------------------------------+
|                           Relational Database Layer                             |
|  - Development Mode: H2 In-Memory (jdbc:h2:mem:stay_pulse_db)              |
|  - Production Mode: MySQL 8.0 (Configurable via application.properties)         |
+---------------------------------------------------------------------------------+
```

---

## 4. Prerequisites

Ensure the following runtimes are installed:
- **Java Development Kit (JDK):** Java 17 or higher (Java 22 verified)
- **Apache Maven:** 3.8+ (Maven 3.9.6 verified)
- **Node.js:** 18.0.0+ (Node.js 20.x / 24.x verified)
- **NPM:** 9.0.0+

---

## 5. Quick Start & Setup Instructions

### Option A: Running with Docker Compose (Recommended)
You can boot the full stack (MySQL 8, Spring Boot Backend API, and Angular 19 Dashboard) with a single command:

```bash
docker-compose up --build
```
- **Frontend Dashboard:** `http://localhost:4200`
- **Backend API:** `http://localhost:8080/api`
- **Swagger Documentation:** `http://localhost:8080/swagger-ui/index.html`

---

### Option B: Running Locally (Manual Build)

### Step 1: Start the Spring Boot Backend (Port 8080)
```bash
cd stay-pulse-api
mvn clean package -DskipTests
java -jar target/stay-pulse-api-1.1.0.jar
```
Backend API will be running live at: 👉 **`http://localhost:8080`**  
OpenAPI / Swagger UI sandbox at: 👉 **`http://localhost:8080/swagger-ui/index.html`**

### Step 2: Start the Angular Frontend (Port 4200)
```bash
cd frontend
npm install
npm start
```
Frontend web dashboard will be live at: 👉 **`http://localhost:4200`**

---

## 6. Database Setup & Sample Data Seeder

### Development Mode (Default)
The application includes an **idempotent Sample Data Seeder** ([`SampleDataLoader.java`](stay-pulse-api/src/main/java/com/mohana/staypulse/config/SampleDataLoader.java)) that seeds **23 realistic, fictional reservations** across 4 properties (*Grand Horizon Resort*, *Starlight Palace Hotel*, *Royal Palm Haven*, *Azure Bay Suites*) on initial startup when the table is empty (`count == 0`).
- **No duplicates** will ever be created on restart.
- No real personal information is used.

### Disabling Sample Data in Production
To run in production without demo data:
1. Set `app.data.seed.enabled=false` in `application.properties`
2. Or run with the `prod` profile:
   ```bash
   java -jar target/stay-pulse-api-1.1.0.jar --spring.profiles.active=prod
   ```

---

## 7. 5-Minute Demonstration Script (Ideas Company Presentation)

Follow this structured script when presenting the project to stakeholders or interviewers:

```
[0:00 - 1:00] EXECUTIVE OVERVIEW
- Open http://localhost:4200/dashboard
- Point out the 5 KPI summary cards: Total Revenue ($39,990.00), Total Reservations (23), Occupancy Rate (91.3%), ADR ($1,904.29), Cancellations (2).
- Highlight that cancellations ($1,770.00) are automatically excluded from revenue figures at the database engine tier.

[1:00 - 2:00] CHARTS & LEADERBOARDS
- Hover over the Monthly Revenue Trend line chart to view month-by-month earnings ($1,850 in May -> $7,600 in Dec).
- Hover over the Occupancy Status Donut chart (Checked-Out: 11, Confirmed: 8, Checked-In: 2, Cancelled: 2).
- Review the Top Hotel Properties Leaderboard.

[2:00 - 3:00] DATE-RANGE FILTERING
- Click the "This Month" and "Last 3 Months" filter presets to showcase instant reactive sub-dataset recalculations.

[3:00 - 4:00] RESERVATIONS CRUD & LIVE VALIDATION
- Click 'Bookings' in the top navbar.
- Search for "Vance" or "Presidency" in the search box.
- Click '+ Add New Booking'. Enter Check-out earlier than Check-in to show instant client-side date validation.
- Create a valid booking for "Diana Prince" ($1,250.00). Point out the floating toast notification and automatic table refresh to 24 records.

[4:00 - 5:00] DEEP-DIVE ANALYTICS & SWAGGER EXPLORER
- Switch to 'Analytics' to demonstrate the dynamic Top N Limit Selector (Top 3, Top 5, Top 10).
- Click '⚡ Swagger' in the navbar to open http://localhost:8080/swagger-ui/index.html and execute a live REST request.
```

---

## 8. Automated Testing & Quality Assurance

The application features a complete automated test suite:
- **Backend Tests:** 29 JUnit 5 / Spring Boot Tests covering controllers, services, JPQL repositories, and integration flows.
- **Execution Command:**
  ```bash
  cd stay-pulse-api
  mvn test
  ```
  **Results:** `Tests run: 29, Failures: 0, Errors: 0, Skipped: 0` (100% passing).
- **Integration Test Script:** An automated end-to-end PowerShell script (`run_integration_tests.ps1`) testing CORS preflight, analytical calculations, full CRUD cycles, 400 validation rejections, 404 lookups, and SPA routing.

---

## 9. Input Validation & Security Controls

- **Date Range Constraint:** Strict validation ensuring `checkOutDate > checkInDate` on both Angular forms and Spring Boot controllers.
- **Bean Validation:** `@NotBlank`, `@NotNull`, `@Min(1)`, and `@DecimalMin("0.01")` annotations on all incoming DTOs.
- **Rate Limiting & Throttling:** Sliding-window rate limiting filter enforcing a 100 req/min quota per IP address, with `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` headers. Exceeded requests return `429 Too Many Requests` with a `Retry-After` header.
- **RFC-7807 Error Responses:** Standardized JSON error payload with timestamp, HTTP status, error message, trace ID, and validation field mappings.
- **Frontend Resilience:** Animated loading spinners, graceful empty-state placeholder cards, floating toast alerts, and connection offline banners with retry triggers.

---

## 10. REST API Endpoint Catalog

| HTTP Method | API Path | Responsibility | Status Codes |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/bookings` | Create new hotel reservation | `201 Created`, `400 Bad Request` |
| `GET` | `/api/bookings` | List all reservations (supports query params: `hotel`, `roomType`, `status`, `checkInFrom`, `checkInTo`) | `200 OK` |
| `GET` | `/api/bookings/{id}` | Get single reservation by ID | `200 OK`, `404 Not Found` |
| `PUT` | `/api/bookings/{id}` | Update existing reservation | `200 OK`, `400 Bad Request`, `404 Not Found` |
| `DELETE` | `/api/bookings/{id}` | Delete reservation record | `204 No Content`, `404 Not Found` |
| `GET` | `/api/bookings/hotel/{hotelName}` | Filter bookings by hotel name | `200 OK` |
| `GET` | `/api/analytics/total-revenue` | Cumulative realized revenue (excluding cancelled) | `200 OK` |
| `GET` | `/api/analytics/revenue-by-hotel` | Revenue breakdown by hotel property | `200 OK` |
| `GET` | `/api/analytics/revenue-by-month` | Time-series monthly revenue trends with MoM growth (`YYYY-MM`) | `200 OK` |
| `GET` | `/api/analytics/revenue-by-room-type` | Revenue and yield distribution by room category | `200 OK` |
| `GET` | `/api/analytics/operational-metrics` | Hospitality KPIs (ADR, ALOS, Total Room Nights, Cancellation Rate) | `200 OK` |
| `GET` | `/api/analytics/booking-count-by-status` | Operational booking status counts | `200 OK` |
| `GET` | `/api/analytics/average-revenue` | Mean revenue yield per active booking | `200 OK` |
| `GET` | `/api/analytics/top-hotels?limit=5` | Ranked top $N$ hotel properties | `200 OK` |
| `GET` | `/api/analytics/export/csv` | Download complete booking records as CSV | `200 OK` |
| `GET` | `/actuator/health` | Spring Boot health and readiness probe | `200 OK` |

---

## 11. Completed Features & Remaining Limitations Checklist

### ✅ Completed & Fully Verified Features
- [x] Full-Stack decoupled microservice architecture (Angular 19 + Spring Boot 3 + Java 22)
- [x] Executive Dashboard with core KPI summary cards with trend percentage indicators
- [x] Hospitality Operational Metrics (Average Daily Rate ADR, Average Length of Stay ALOS, Total Room Nights)
- [x] Room Category Revenue Distribution doughnut chart and breakdown table
- [x] Time-series Monthly Revenue Yield Trend with Month-over-Month (MoM) growth calculations
- [x] Full CRUD Reservations Manager with real-time search, multi-filters, and date filtering
- [x] Add/Edit Modal Form with stay night duration preview and strict validation
- [x] Delete confirmation modal dialog with zero accidental data loss
- [x] Floating Toast notification system for instant user feedback
- [x] Safe development-only Sample Data Loader with 23 realistic fictional records
- [x] OWASP standard HTTP response security headers filter (`X-Frame-Options`, `X-Content-Type-Options`, CSP)
- [x] Standardized RFC-7807 problem details error handling with correlation trace IDs
- [x] In-memory Spring Cache abstraction with automatic cache invalidation on booking mutations
- [x] One-click CSV financial reporting export engine in UI and REST API
- [x] Multi-stage Dockerfiles and Docker Compose orchestration
- [x] GitHub Actions CI automated build and test pipelines
- [x] 35+ passing JUnit 5 / Jasmine automated tests
- [x] OpenAPI 3.0 / Swagger UI documentation integration (v1.1.0)

### ⏳ Remaining Limitations & Roadmap Enhancements
- [ ] **Role-Based Access Control (RBAC):** Authentication & authorization via Spring Security with OAuth2 / JWT tokens for Manager vs Receptionist roles.
- [ ] **Dynamic Room Inventory Allocation:** Tracking physical room numbers with automated overbooking locks.
- [ ] **PMS Integration Webhooks:** Real-time bi-directional synchronization with external systems (e.g. Opera, Cloudbeds, Amadeus).

---

## 👤 Author & Maintainer
- **Engineer:** Mohana Prasath R
- **Portfolio:** [mohanaprasath.in](https://mohanaprasath.in)
- **GitHub:** [@MohanaPrasathR](https://github.com/MohanaPrasathR)
- **LinkedIn:** [Mohana Prasath R](https://www.linkedin.com/in/mohana-prasath-r-6268b132a/)

## ⚙️ Configuration Reference

| Variable | Default | Purpose |
|---|---|---|
| `DB_URL` | `jdbc:h2:mem:stay_pulse_db` | JDBC connection string |
| `DB_USERNAME` / `DB_PASSWORD` | `sa` / *(empty)* | Database credentials |
| `DB_DRIVER` | `org.h2.Driver` | JDBC driver class |
| `CORS_ALLOWED_ORIGINS` | `*` | Comma-separated allowed origin patterns |
| `APP_SEED_ENABLED` | `true` | Seed sample reservations on an empty database |
| `RATE_LIMIT_TRUST_FORWARDED_HEADERS` | `false` | Identify rate-limited clients by `X-Real-IP` set by a trusted proxy (`true` in `docker-compose.yml`) |

## 📄 Paging & Validation

`GET /api/bookings/paged` accepts `page` (>= 0), `size` (1-100), `sortBy` and `sortDir` (`asc` / `desc`).
Allowed sort fields are `id`, `hotelName`, `guestName`, `checkInDate`, `checkOutDate`, `guests`, `roomType`,
`bookingStatus`, `totalRevenue` and `createdAt`; unknown values fall back to `createdAt`.
Out-of-range `page` / `size` values return `400 Bad Request` with `errorCode: CONSTRAINT_VIOLATION`.

## 🚦 Rate Limiting

Every API response carries `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset` headers.
Clients exceeding **100 requests per minute** receive `429 Too Many Requests` with a `Retry-After` header.
By default clients are identified by their socket address and forwarding headers are ignored, because any client
can set `X-Forwarded-For` to dodge the limit. Behind a proxy you control, set `RATE_LIMIT_TRUST_FORWARDED_HEADERS=true`:
the API then uses the proxy-set `X-Real-IP` (or the last `X-Forwarded-For` hop). The Docker setup does this, and its
nginx frontend overwrites both headers with the real client address. Swagger, Actuator and the H2 console are exempt.
The H2 console is disabled under the `prod` profile.

## 📤 CSV Export Safety

Exported CSV files quote free-text columns and prefix values that start with `=`, `+`, `-`, `@`, tab or carriage return
with an apostrophe, so spreadsheet applications never evaluate guest or hotel names as formulas.

## 🩺 Health Probes

| Endpoint | Use |
|---|---|
| `/actuator/health` | Overall health including the Stay Pulse database indicator |
| `/actuator/health/liveness` | Container liveness (used by the Docker `HEALTHCHECK`) |
| `/actuator/health/readiness` | Readiness for traffic |

## 🧪 Running the Tests

```bash
# Backend (unit, web-layer, repository and integration tests)
cd stay-pulse-api && mvn verify

# Frontend production build
cd frontend && npm ci && npm run build
```

## 🛠️ Troubleshooting

- **Frontend cannot reach the API:** check `apiUrl` in `frontend/src/environments/environment.ts` and `CORS_ALLOWED_ORIGINS`.
- **HTTP 429 during load tests:** the limiter allows 100 requests/minute per client IP; honour the `Retry-After` header.
- **Port 8080 already in use:** run with `--server.port=8081` and update the frontend `apiUrl`.
- **MySQL connection refused in Docker:** wait for the `mysql-db` health check, then restart `backend-api`.

## 📜 License & Contributing

Released under the [MIT License](LICENSE). Contributions are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).
