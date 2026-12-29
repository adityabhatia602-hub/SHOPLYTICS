# Shoplytics

Shoplytics is a retail business intelligence and analytics SaaS platform for small and medium-sized retail businesses. It is built as one React frontend, one FastAPI backend, and one central PostgreSQL database.

**Current status: Stage 1 foundation milestone is complete.** Authentication, the shared application layout, the REST API conventions, the database schema and the analytics dependencies are in place. The eight analytics modules are not built yet.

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
- **Auth**: bcrypt password hashes, signed JWT access tokens with a `jti`. Logout stores the `jti` in `revoked_tokens`, so a logged-out token stops working immediately.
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
    services/auth_service.py
    analytics/              reserved for sales, product, inventory, forecasting,
                            customer segmentation and recommendation logic
    utils/                  reserved for validators, file processing, calculations
  tests/                    pytest + TestClient against PostgreSQL test DB
  alembic/                  migrations (initial schema applied)
  requirements.txt
  .env.example
frontend/
  src/
    components/             Logo, Alert, FormField, ProtectedRoute
    layouts/                AuthLayout, AppLayout (sidebar + header shell)
    pages/                  LoginPage, RegisterPage, NotFoundPage
    modules/                dashboard (foundation shell) + empty folders for
                            sales, products, inventory, forecasting, customers,
                            recommendations, reports
    services/               api.js (shared Axios instance), authService.js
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
- `sales_items` (sales_item_id, sale_id, product_id, quantity, unit_price, unit_cost)
- `inventory` (inventory_id, business_id, product_id, current_stock, reorder_level, updated_at; unique per business + product)
- `stock_movements` (movement_id, business_id, product_id, movement_type, quantity, movement_date, notes)
- `suppliers` (supplier_id, business_id, supplier_name, contact_information, created_at)
- `revoked_tokens` (jti, expires_at, revoked_at)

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
| GET | `/health` | Check API and database connectivity |

Endpoints planned for the next stages: dashboard, sales, products, inventory, forecasting, customers, recommendations and reports, at the paths agreed in the architecture plan.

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

The 12 tests cover health, register, login, `/auth/me`, logout revocation, duplicate email handling, input validation, wrong credentials, missing/invalid tokens, password hashing in the database, and separate businesses per user. Tests run against `shoplytics_test`.

## Roadmap

1. **Foundation** - complete (this milestone).
2. **Core modules** - Business Overview and Sales Intelligence, Product Intelligence, Inventory Intelligence.
3. **Advanced analytics** - Demand Forecasting, Customer Intelligence, Business Recommendations.
4. **Finalisation** - Reports, security checks, performance, deployment, documentation.

Analytics dependencies (pandas, numpy, scikit-learn, statsmodels) and Plotly.js are installed and ready for the module stages. No analytical results are hardcoded in the UI. The dashboard shows only account and business data returned by `/api/v1/auth/me`.
