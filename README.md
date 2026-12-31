# Shoplytics

Shoplytics is a retail business intelligence and analytics SaaS platform for small and medium-sized retail businesses. It is built as one React frontend, one FastAPI backend, and one central PostgreSQL database.

**Current status: Stage 1 foundation and Module 1 (Business Overview & Dashboard) are complete.** Authentication, the shared application layout, the REST API conventions, the database schema and the analytics dependencies are in place. The dashboard shows real KPIs, a revenue trend and recent transactions for the selected date range. The other analytics modules are not built yet.

## Architecture

```
React (Vite + Tailwind + Axios + Plotly.js + React Router)
        |
        |  REST API  /api/v1/*
        v
FastAPI (routers -> services -> analytics -> SQLAlchemy models)
        |
        |  psycopg + SQLAlchemy + Alembic migrations
        v
PostgreSQL (single central database, business_id isolation on every table)
```

- **Modular monolith**: one backend app, one frontend app, one database.
- **Layering**: `api/endpoints` handle HTTP only. `services` hold business logic. `analytics` holds analytical calculations (added per module). `models` and `schemas` define persistence and validation.
- **Business isolation**: every business entity carries `business_id`. Endpoints that need business data use the `get_current_business` dependency, which derives the business from the JWT user. A client cannot choose another business by changing a URL parameter.
- **Auth**: bcrypt password hashes, signed JWT access tokens with a `jti`. Logout stores the `jti` in `revoked_tokens`, so a logged-out token stops working immediately. Expired revoked-token rows are deleted by one indexed query on each successful login and logout. Unexpired revocations and rows without an expiry stay intact.
- **Config**: environment variables loaded through `pydantic-settings`. Secrets are never committed.

## Project structure

```
backend/
  app/
    main.py                 FastAPI app, CORS, exception handlers, /health
    core/                   config.py, security.py, dependencies.py, exceptions.py
    database/               connection.py (engine, session), base.py
    models/                 user, business, category, product, customer,
                            sales, inventory, supplier, revoked_token
    schemas/                Pydantic request/response schemas
    api/
      router.py             central /api/v1 router
      endpoints/auth.py     register, login, logout, me
      endpoints/dashboard.py  overview, revenue-trend, recent-transactions
    services/auth_service.py
    services/dashboard_service.py  SQL aggregation, KPI formulas, date ranges
    analytics/              reserved for sales, product, inventory, forecasting,
                            customer segmentation and recommendation logic
    utils/                  reserved for validators, file processing, calculations
  tests/                    pytest + TestClient against PostgreSQL test DB
  alembic/                  migrations (initial schema + nullable unit_cost applied)
  requirements.txt
  .env.example
frontend/
  src/
    components/             Logo, Alert, FormField, ProtectedRoute
    layouts/                AuthLayout, AppLayout (sidebar + header shell)
    pages/                  LoginPage, RegisterPage, NotFoundPage
    modules/                dashboard (Module 1 dashboard) + empty folders for
                            sales, products, inventory, forecasting, customers,
                            recommendations, reports
    services/               api.js (shared Axios instance), authService.js,
                            dashboardService.js
    context/AuthContext.jsx session state, login/register/logout, /auth/me restore
    App.jsx, main.jsx
```

## Database schema

Applied by the initial Alembic migration:

- `users` (user_id, name, email unique, password_hash, created_at)
- `businesses` (business_id, owner_id -> users, business_name, business_type, location, created_at)
- `categories` (category_id, business_id, category_name, unique per business)
- `products` (product_id, business_id, category_id, product_name, selling_price, cost_price, created_at)
- `customers` (customer_id, business_id, customer_name, contact_information, created_at)
- `sales` (sale_id, business_id, customer_id, sale_date, total_amount, discount, status, created_at)
- `sales_items` (sales_item_id, sale_id, product_id, quantity, unit_price, unit_cost nullable; NULL means the historical cost was not available, 0 is a recorded zero cost)
- `inventory` (inventory_id, business_id, product_id, current_stock, reorder_level, updated_at; unique per business + product)
- `stock_movements` (movement_id, business_id, product_id, movement_type, quantity, movement_date, notes)
- `suppliers` (supplier_id, business_id, supplier_name, contact_information, created_at)
- `revoked_tokens` (jti, expires_at, revoked_at; expired rows are cleaned on login and logout)

All primary keys are UUIDs. Foreign keys use `ON DELETE CASCADE` or `SET NULL` where appropriate, and transactional write paths use the SQLAlchemy session.

## REST API

Base prefix: `/api/v1`. Interactive docs: http://127.0.0.1:8000/docs (Swagger UI) and `/redoc`.

Implemented in this milestone:

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/v1/auth/register` | Create a user and its first business, return JWT |
| POST | `/api/v1/auth/login` | Log in with email and password, return JWT |
| POST | `/api/v1/auth/logout` | Revoke the current token |
| GET | `/api/v1/auth/me` | Return the authenticated user and active business |
| GET | `/api/v1/dashboard/overview` | KPI cards for a date range, with previous-period comparison |
| GET | `/api/v1/dashboard/revenue-trend` | Revenue over time (daily, weekly or monthly) for a date range |
| GET | `/api/v1/dashboard/recent-transactions` | Transactions in a date range, latest first, with pagination |
| GET | `/health` | Check API and database connectivity |

All dashboard endpoints accept `start_date` and `end_date` (UTC dates, inclusive) and default to the last 30 UTC days. Every query is scoped to the business of the authenticated user through `get_current_business`.

Endpoints planned for the next stages: sales, products, inventory, forecasting, customers, recommendations and reports.

## Local setup

Prerequisites: Python 3.13, Node.js 20+, PostgreSQL 16 running locally.

### 1. Database

```bash
# Start PostgreSQL (Homebrew example)
brew services start postgresql@16

# Create the databases
createdb shoplytics
createdb shoplytics_test   # used only by pytest
```

### 2. Backend

```bash
cd backend
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # edit DATABASE_URL and set a strong SECRET_KEY
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The local `.env` used in this workspace connects as the current macOS user with `postgresql+psycopg://adityabhatia@127.0.0.1:5432/shoplytics`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev                 # http://127.0.0.1:5173
```

The Vite dev server proxies `/api` to `http://127.0.0.1:8000`. To point at another API host, set `VITE_API_URL` (see `frontend/.env.example`).

## Environment variables (backend)

| Variable | Purpose |
| --- | --- |
| `APP_NAME`, `ENVIRONMENT` | Display name and runtime environment |
| `API_V1_PREFIX` | API prefix, default `/api/v1` |
| `SECRET_KEY` | JWT signing key. Must be strong and private in production |
| `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | Token settings (HS256, 60 min) |
| `DATABASE_URL` | PostgreSQL URL using the `psycopg` driver |
| `TEST_DATABASE_URL` | Database used by pytest |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |

## Tests

```bash
cd backend
.venv/bin/python -m pytest
```

The 41 tests cover health, register, login, `/auth/me`, logout revocation, expired revoked-token cleanup, duplicate email handling, input validation, wrong credentials, missing/invalid tokens, password hashing in the database, separate businesses per user, and the dashboard (KPIs, gross profit with positive, zero, NULL and missing item costs, UTC midnight boundaries, timezone-aware sale dates, date filters, revenue trend granularity, transaction ordering and pagination, validation, authentication and business isolation). Tests run against `shoplytics_test`.

## Dashboard module (Module 1)

Endpoints: `/api/v1/dashboard/overview`, `/api/v1/dashboard/revenue-trend` and `/api/v1/dashboard/recent-transactions`. All calculations use SQL aggregation, not full-table loads.

- **Timezone**: all date filters are UTC calendar days. A range includes sales from `start_date` 00:00 UTC to `end_date + 1 day` 00:00 UTC. The previous period has the same number of days and ends one day before `start_date`. API timestamps are timezone-aware and returned in UTC. The UI shows transaction times in UTC with a `UTC` label, so display and filters use the same day boundaries.
- **Completed sales only**: sales with `status = 'completed'` count as orders. Cancelled and voided sales are excluded from KPIs and the trend. The recent transactions table shows all statuses so the order status column is meaningful.
- **Total revenue** = SUM(`sales.total_amount`) for completed sales. `total_amount` is treated as the net amount after discount.
- **Total orders** = COUNT of completed sales.
- **Average order value** = revenue / completed orders. It is 0.00 when there are no orders.
- **Gross profit** = revenue - COGS, where COGS = SUM(`sales_items.quantity * sales_items.unit_cost`) for items of completed sales. `unit_cost` is the historical cost saved on each sale item, so `products.cost_price` is never used. A `unit_cost` of 0 is a valid recorded cost. A `NULL` `unit_cost` means the cost was missing when the sale was recorded. A completed sale has complete cost data when it has at least one item and no item has a NULL `unit_cost`. Sales with no item rows, or with any NULL item cost, are counted in `orders_missing_cost_data` and `has_complete_cost_data` is false; the UI shows a note. COGS adds only known item costs.
- **Gross profit margin** = gross profit / revenue * 100. It is null when revenue is 0.
- **Comparison**: `change_percent` = (current - previous) / |previous| * 100. It is null and `comparison_available` is false when the previous period has no completed sales (or a zero value). For the margin, this is the relative change of the margin percent.
- **Revenue trend**: daily when the range is 31 days or fewer, weekly (weeks start on Monday) for 32 to 180 days, monthly for longer ranges. Every bucket in the range is returned; buckets without sales have zero revenue, so the chart has no fabricated values. Plotly.js is split into its own chunk and loaded only when the chart is shown, so the login and register pages do not download chart code.
- **Limitations**: the `sales` table has no payment status column, so `payment_status` is null and the UI shows "Not recorded". Payment tracking is deferred to Module 2. The business table has no currency column, so the UI formats money in INR (`₹`); change the constants in `frontend/src/modules/dashboard/formatters.js` when a currency setting is added.

## Roadmap

1. **Foundation** - complete.
2. **Business Overview & Dashboard (Module 1)** - complete.
3. **Core modules** - Sales Intelligence, Product Intelligence, Inventory Intelligence.
4. **Advanced analytics** - Demand Forecasting, Customer Intelligence, Business Recommendations.
5. **Finalisation** - Reports, security checks, performance, deployment, documentation.

Analytics dependencies (pandas, numpy, scikit-learn, statsmodels) and Plotly.js are installed and ready for the module stages. No analytical results are hardcoded in the UI. The dashboard uses the installed Plotly.js (`plotly.js-dist-min` with `react-plotly.js`) for the revenue trend chart.
