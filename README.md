# SmartShop Telegram Bot

A complete Telegram storefront with a real ABA PayWay / KHQR payment flow and a React admin dashboard.

- **Bot**: aiogram 3, Khmer + English UI, catalogue, search, cart, coupons, checkout FSM, orders, favourites, promotions.
- **API**: FastAPI + SQLAlchemy 2 async, JWT admin auth, rate limiting, audit log, Excel export.
- **Payments**: ABA PayWay purchase + dynamic KHQR, signed callbacks, authoritative transaction verification, exact amount/currency/tran_id checks, idempotent settlement, refunds.
- **Dashboard**: Vite + React + Tailwind, sales charts, product/category/inventory CRUD, orders, customers, payments, coupons, settings.
- **Deployment**: Docker Compose with PostgreSQL, Redis, API, bot and Nginx (TLS-ready).

Everything in this repository is runnable source code — there are no pseudocode stubs. The only feature that requires external credentials is live ABA PayWay settlement.

---

## Table of contents

1. [Quick start (local, SQLite)](#quick-start-local-sqlite)
2. [Running the bot](#running-the-bot)
3. [Admin dashboard](#admin-dashboard)
4. [Tests](#tests)
5. [Database and migrations](#database-and-migrations)
6. [ABA PayWay / KHQR setup](#aba-payway--khqr-setup)
7. [Payment security model](#payment-security-model)
8. [PaaS deployment (Railway)](#paas-deployment-railway)
9. [Docker deployment](#docker-deployment)
10. [Environment variables](#environment-variables)
11. [API overview](#api-overview)
12. [Project structure](#project-structure)
13. [Phase-by-phase delivery map](#phase-by-phase-delivery-map)
14. [Production checklist](#production-checklist)
15. [Troubleshooting](#troubleshooting)

---

## Quick start (local, SQLite)

Requirements: **Python 3.11+** (tested on 3.14), pip. Node.js 18+ and pnpm are only needed if you want to rebuild the dashboard.

```bash
cd smartshop_bot

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
```

Edit `.env` and set at least:

```dotenv
SECRET_KEY=<long random string, 32+ chars>
ADMIN_EMAIL=admin@smartshop.local
ADMIN_PASSWORD=ChangeMe123!
BOT_TOKEN=<your bot token from @BotFather>   # optional for API-only work
```

Generate a secret with:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Create the schema and demo data (4 categories, 6 products, 2 coupons, settings, superadmin):

```bash
python3 -m database.seeders.seed
# or reset everything: python3 -m database.seeders.seed --reset
```

Build the admin dashboard once so FastAPI can serve it (requires Node.js + pnpm; skip if `admin_dashboard/dist/` already exists):

```bash
cd admin_dashboard
corepack enable
pnpm install
pnpm build
cd ..
```

Start the API:

```bash
python3 -m uvicorn backend.main:app --reload --port 8000
```

Open:

- Health: <http://localhost:8000/api/health>
- OpenAPI docs: <http://localhost:8000/api/docs>
- Admin dashboard: <http://localhost:8000/admin/>
- Default login: `admin@smartshop.local` / `ChangeMe123!`

> If `admin_dashboard/dist/` exists, FastAPI serves the dashboard at `/admin/` with SPA fallback. Build it as shown above after frontend changes. Without `dist/`, the API, bot and docs still run; only `/admin/` is unavailable.

### Local notes

- Default database is `sqlite+aiosqlite:///./data/smartshop.db`. Change `DATABASE_URL` for PostgreSQL.
- `init_db()` creates tables automatically on startup for development. In production use Alembic (the container entrypoint does this).
- `ABA_ENABLED=false` runs a **development** payment mode: a locally generated QR is shown and orders can only be settled through the admin **Simulate payment** action. Simulation is hard-blocked when `ENVIRONMENT=production` or `ABA_ENABLED=true`.

---

## Running the bot

Set `BOT_TOKEN` in `.env`, then choose one of:

**Combined process (single small VPS / phone)** — bot runs inside the API process while `BOT_ENABLED=true`:

```bash
BOT_ENABLED=true python3 -m uvicorn backend.main:app --port 8000
```

**Separate bot process** (recommended with Docker):

```bash
cd smartshop_bot
python3 -m bot.main
```

Bot commands: `/start`, `/menu`, `/help`, `/cancel`.

Bot UI (Khmer 🇰🇭 / English 🇬🇧 switchable):

- 🏠 Home · 🛍 Shop · 🔎 Search · 🗂 Categories · 🛒 Cart
- 📦 My Orders · ❤️ Favorites · 🎁 Promotions · 📞 Contact · 👤 Account · 🌐 Language

Checkout is a guided FSM: name → phone → address → province → notes → currency (USD/KHR) → confirmation. On confirmation the order is created, a signed PayWay purchase is started, the KHQR is sent as a photo, and a background task polls verification until the QR expires.

---

## Admin dashboard

Source: `admin_dashboard/`. Build once so FastAPI can serve it:

```bash
cd admin_dashboard
corepack enable
pnpm install
pnpm build          # outputs dist/ with base path /admin/
```

In this working tree `dist/` is already built, so `http://localhost:8000/admin/` works immediately. If you clone the repository without `dist/`, run `pnpm build` once (the Docker image builds it automatically).

For live frontend development:

```bash
cd admin_dashboard
pnpm dev            # http://localhost:5173, proxies /api and /uploads to :8000
```

Pages:

| Page | Features |
| --- | --- |
| **Dashboard** | Revenue/orders charts, today + lifetime stats, top products, recent orders |
| **Products** | CRUD, images, price/discount, stock, status, type (physical/digital), category manager |
| **Orders** | Filters (status, date, search), detail, status transitions, delivery/tracking, verify/retry/simulate payment, Excel export |
| **Customers** | Search, profile, order history, block/unblock |
| **Payments** | Status counts, filter, verification, refunds (full/partial), daily report |
| **Promotions** | Coupon CRUD (percent/fixed, minimum spend, limits, expiry) |
| **Settings** | Store, contact, currency and delivery settings (ABA secrets stay in env) |

---

## Tests

The test suite covers auth, storefront, cart/coupon math, order lifecycle, payment guardrails, webhook idempotency, admin APIs, settings secrecy and audit logging.

```bash
cd smartshop_bot
pip install -r requirements-dev.txt
python3 -m pytest
```

Expected: `30 passed`. The tests use an isolated SQLite file (`tests/test_smartshop.db`) that is created and deleted automatically.

Useful subsets:

```bash
python3 -m pytest tests/test_payments.py -v
python3 -m pytest tests/test_admin_api.py -v
```

---

## Database and migrations

Models live in `backend/models/` (19 tables):

`users`, `admins`, `categories`, `products`, `product_images`, `carts`, `cart_items`, `orders`, `order_items`, `payments`, `payment_webhooks`, `coupons`, `coupon_usages`, `addresses`, `delivery`, `notifications`, `settings`, `audit_logs`, plus `favorites` for the bot favourites feature.

Alembic is configured in `alembic/` and reads `DATABASE_URL` from the environment:

```bash
python3 -m alembic upgrade head
python3 -m alembic revision --autogenerate -m "describe change"
```

The initial migration (`alembic/versions/38610dd6c897_initial_schema.py`) creates the full schema on SQLite and PostgreSQL.

---

## ABA PayWay / KHQR setup

1. Obtain sandbox or production credentials from ABA PayWay (merchant ID + API key).
2. Set in `.env`:

```dotenv
ABA_ENABLED=true
ABA_ENV=sandbox
ABA_MERCHANT_ID=your_merchant_id
ABA_API_KEY=your_api_key
ABA_BASE_URL=https://checkout-sandbox.payway.com.kh
ABA_PAYMENT_OPTION=abapay_khqr
ABA_QR_LIFETIME_MINUTES=15
PUBLIC_BASE_URL=https://your-domain.com
ABA_RETURN_URL=https://your-domain.com/api/webhooks/aba/return
ABA_CONTINUE_URL=https://your-domain.com/api/webhooks/aba/return
ABA_WEBHOOK_URL=https://your-domain.com/api/webhooks/aba/payway
```

3. Register `ABA_WEBHOOK_URL` in the PayWay merchant portal. It must be public HTTPS.
4. Restart the API and place a test order from Telegram. The bot shows a real KHQR; scan it with the ABA app.

Payment flow:

1. Bot creates a pending order and a signed `purchase` request (`tran_id`, amount in the order currency, USD snapshot, items).
2. PayWay returns a QR string; the backend renders it to `uploads/qr/<tran_id>.png` and sends it to the customer.
3. PayWay calls the webhook. The payload is logged in `payment_webhooks` and deduplicated by event hash; its signature is checked best-effort.
4. The webhook **never** marks an order paid by itself. It calls `check-transaction-2` and only settles when the provider reports approved, the status is paid, and **amount + currency + tran_id match exactly**.
5. On success: payment → `paid`, order → `confirmed`, stock deducted once (row lock + idempotency), coupon usage recorded, delivery row created, customer/admin notifications written.
6. Repeated webhooks, repeated verification and repeated settlements are idempotent; stock is never deducted twice.

Production base URL: `https://checkout.payway.com.kh` (`ABA_ENV=production`).

> Live ABA calls cannot be exercised in this repository without merchant credentials. Sandbox request signing, verification, mismatch handling and refunds are fully implemented and covered by tests with mocked provider results.

---

## Payment security model

- **No trust in screenshots or callback bodies.** Only `check-transaction-2` is authoritative.
- **Amount, currency and tran_id checks** before any money is recognised; mismatches stay pending and are logged.
- **Signed requests** (HMAC-SHA512, base64) with the documented field order.
- **Webhook deduplication** by SHA-256 of the canonical payload, stored with headers and processing result.
- **Idempotent settlement** via payment status checks and row-level locking; `mark_paid` returns early when already paid.
- **Expiry**: stale QR payments are marked expired by a background loop and on new payment creation.
- **Refunds**: full or partial, validated against the paid amount and recorded on the payment.
- **Secrets only in env**. The settings API never returns ABA credentials and rejects attempts to store them in the database.
- **Rate limiting** on login and bot actions; JWT access tokens; admin audit log.
- **Simulation** (`/simulate-payment`) is disabled unless `ENVIRONMENT != production` and `ABA_ENABLED=false`.

---

## PaaS deployment (Railway)

No server to manage. Railway builds the included `Dockerfile`, provisions managed PostgreSQL, and gives you a public HTTPS domain.

**Full step-by-step guide: [`docs/deploy-railway.md`](docs/deploy-railway.md)** — GitHub push, database reference, volume, variables, domain, ABA webhook, verification and troubleshooting.

Short version:

1. Push this directory to a GitHub repository.
2. Railway → **New Project → Deploy from GitHub repo**.
3. Add **PostgreSQL**, then reference its `DATABASE_URL` in the web service.
4. Add a **Volume** mounted at `/app/uploads`.
5. Set the variables listed in the guide, including `BOT_ENABLED=true`, `ABA_ENABLED=true`, production PayWay credentials and the Railway HTTPS URLs.
6. Deploy, open `https://<service>.up.railway.app/admin/`, register `https://<service>.up.railway.app/api/webhooks/aba/payway` in the ABA portal, then make a live test payment.

The included [`railway.json`](railway.json) configures the Dockerfile builder and the `/api/health` health check. The same image works on Render and Fly.io; see the guide's final section.

> Keep **one replica**. The Telegram bot polls inside the API container, and both must share the single `/app/uploads` volume.

---

## Docker deployment

```bash
cd smartshop_bot
cp .env.example .env
# edit .env: SECRET_KEY, ADMIN_PASSWORD, POSTGRES_PASSWORD, BOT_TOKEN,
#           PUBLIC_BASE_URL, ABA_* and ABA WEBHOOK URLs
docker compose up -d --build
```

What happens:

- `db` (PostgreSQL 16) and `redis` (Redis 7) start with health checks and persistent volumes.
- `api` builds the dashboard in a Node stage, installs Python deps, waits for PostgreSQL, runs `alembic upgrade head`, seeds idempotently, then serves FastAPI.
- `bot` runs `python -m bot.main` in a separate container; it waits for the API to be healthy.
- `nginx` exposes ports 80/443 and proxies `/api/`, `/admin/` and `/uploads/`.

Dashboard: `http://your-host/admin/` (or `https://` once TLS is configured).

### TLS / SSL

The default `docker/nginx.conf` is HTTP-only so the stack starts without certificates. For production:

1. Obtain certificates (Let's Encrypt/Certbot, Cloudflare origin cert, or your CA).
2. Put them in `docker/certs/fullchain.pem` and `docker/certs/privkey.pem`.
3. Replace the nginx config:

```bash
cp docker/nginx.ssl.conf docker/nginx.conf
# edit server_name smartshop.example.com
docker compose restart nginx
```

`docker/nginx.ssl.conf` includes HTTP→HTTPS redirect, TLS 1.2/1.3, HSTS and security headers. Alternatively terminate TLS at a cloud load balancer and keep the HTTP config.

### Compose environment

Compose builds `DATABASE_URL` and `REDIS_URL` automatically. Use `.env` for secrets; do not commit it. The API container writes uploads to the shared `uploads` volume.

---

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `ENVIRONMENT` | `development` | `production` disables dev payment simulation |
| `DEBUG` | `true` | Debug logging / responses |
| `SECRET_KEY` | dev value | JWT signing key — **must change** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `720` | Admin token lifetime |
| `DATABASE_URL` | SQLite file | SQLAlchemy async URL (`postgresql+asyncpg://...`) |
| `REDIS_URL` / `REDIS_ENABLED` | localhost / `false` | Redis for future multi-instance rate limiting/cache |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` / `ADMIN_NAME` | demo values | Seeded superadmin — **must change** |
| `CORS_ORIGINS` | localhost dev origins | Comma-separated allowed origins |
| `BOT_TOKEN` | empty | Telegram bot token |
| `BOT_USERNAME` | `SmartShopBot` | Display username |
| `BOT_ENABLED` | `false` | Start polling inside the API process |
| `ADMIN_TELEGRAM_IDS` | empty | Comma-separated IDs for admin alerts |
| `PUBLIC_BASE_URL` | `http://localhost:8000` | Public URL used in links |
| `STORE_NAME`, `STORE_CURRENCY` | `SmartShop`, `USD` | Store defaults |
| `KHR_EXCHANGE_RATE` | `4100` | USD→KHR snapshot rate |
| `DELIVERY_FEE_USD` | `1.50` | Delivery fee (free over $50 setting) |
| `ABA_ENABLED` | `false` | Enable live PayWay calls |
| `ABA_ENV` | `sandbox` | `sandbox` or `production` |
| `ABA_MERCHANT_ID` / `ABA_API_KEY` | empty | PayWay credentials (env-only) |
| `ABA_BASE_URL` | sandbox URL | PayWay API base |
| `ABA_PAYMENT_OPTION` | `abapay_khqr` | `abapay_khqr`, `abapay`, … |
| `ABA_QR_LIFETIME_MINUTES` | `15` | QR validity window |
| `ABA_RETURN_URL` / `ABA_CONTINUE_URL` | local return URL | Browser return after payment |
| `ABA_WEBHOOK_URL` | local webhook URL | Callback endpoint registered with ABA |
| `ABA_POLL_INTERVAL` | `10` | Seconds between bot verification polls |
| `UPLOAD_DIR` | `./uploads` | Product images + QR PNG storage |
| `MAX_UPLOAD_MB` | `5` | Upload size limit |
| `VITE_API_URL` | empty | Dashboard API base URL (empty = same origin/build-time) |

A complete template is in `.env.example`.

---

## API overview

Public:

- `GET /api/health`
- `GET /api/categories`, `GET /api/products`, `GET /api/products/{id}`
- `GET /api/promotions`, `GET /api/settings/public`
- `POST /api/webhooks/aba/payway`, `GET /api/webhooks/aba/return`

Auth:

- `POST /api/auth/login`, `POST /api/auth/token`
- `GET /api/auth/me`, `POST /api/auth/change-password`

Admin (Bearer JWT):

- `GET /api/admin/dashboard`, `GET /api/admin/reports/monthly`
- Products: `GET/POST /api/admin/products`, `GET/PATCH/DELETE /api/admin/products/{id}`, image endpoints, `POST /api/admin/uploads`
- Categories: `GET/POST /api/admin/categories`, `PATCH/DELETE /api/admin/categories/{id}`
- Orders: `GET /api/admin/orders`, `GET /api/admin/orders/export`, `GET/PATCH /api/admin/orders/{id}`, status/delivery/verify/retry/simulate endpoints
- Payments: `GET /api/admin/payments`, `GET /api/admin/payments/{id}`, verify/refund, daily report
- Customers: `GET /api/admin/customers`, `GET/PATCH /api/admin/customers/{id}`
- Coupons: `GET/POST /api/admin/coupons`, `PATCH/DELETE /api/admin/coupons/{id}`
- Settings: `GET/PUT /api/admin/settings`
- Audit: `GET /api/admin/audit-logs`

Interactive documentation: `/api/docs`.

---

## Project structure

```
smartshop_bot/
├── backend/
│   ├── api/                 # auth, storefront, admin routers, ABA webhooks
│   ├── core/                # config, enums, money, security, rate limiting
│   ├── models/              # SQLAlchemy models (users, catalog, commerce, system)
│   ├── payments/            # signed ABA PayWay client
│   ├── schemas/             # Pydantic request/response models
│   ├── services/            # catalogue, cart, coupons, orders, payments,
│   │                        # notifications, reports, customers, settings
│   ├── db.py                # async engine/session/base
│   └── main.py              # FastAPI app, lifespan, SPA mount
├── bot/
│   ├── handlers/            # start, catalog, cart, checkout, orders, fallback
│   ├── keyboards/           # reply + inline keyboards
│   ├── middlewares/         # DB/user context, rate limiting
│   ├── services/            # Khmer/English i18n, UI helpers
│   ├── states/              # checkout FSM
│   └── main.py              # dispatcher, polling, notification sender
├── admin_dashboard/         # React + Vite + Tailwind dashboard
├── database/seeders/seed.py # idempotent demo data seeder
├── alembic/                 # migration environment + initial revision
├── docker/                  # entrypoint, nginx HTTP/TLS configs
├── docs/deploy-railway.md   # PaaS deployment guide (Railway/Render/Fly)
├── tests/                   # pytest suite (30 tests)
├── Dockerfile
├── docker-compose.yml
├── railway.json             # Railway Dockerfile + health check config
├── requirements.txt
├── requirements-dev.txt     # pytest + pytest-asyncio
└── .env.example
```

---

## Phase-by-phase delivery map

Each phase is implemented in this repository; the "Verify" column is the fastest local check.

| Phase | Delivered | Verify |
| --- | --- | --- |
| **1. Foundation** | Project layout, async config, security (PBKDF2 + JWT), DB engine/session, all models, enums, money helpers, seed data | `python3 -m database.seeders.seed` then start API |
| **2. Database** | 19 tables with indexes/constraints, soft-delete/archival, timestamps, Alembic initial migration | `python3 -m alembic upgrade head` on an empty DB |
| **3. Services** | Catalogue, cart totals, coupons, delivery rules, orders, stock, notifications, settings, reports | `pytest tests/test_cart_and_orders.py` |
| **4. ABA PayWay** | Signed purchase/KHQR, check-transaction-2, refunds, webhook hash verification, QR PNG rendering | `pytest tests/test_payments.py` |
| **5. Payment orchestration** | Pending order → payment, exact match checks, idempotent settlement, webhook log/dedupe, expiry, simulate, refunds | Payment tests + admin simulate flow |
| **6. REST API** | Public storefront, JWT auth, admin catalogue/uploads/audit, orders/export, payments, customers, dashboard/reports, settings, health | `/api/docs`, `pytest tests/test_admin_api.py` |
| **7. Telegram bot** | EN/KM menus, catalogue/search/categories, product detail, cart/coupon, checkout FSM, KHQR delivery + polling, order history, favourites, promotions, contact/account/language, rate limiting | Run `python3 -m bot.main` and place an order |
| **8. Admin dashboard** | React app: login, dashboard charts, products/categories, orders, customers, payments, coupons, settings, toasts, dark mode | `pnpm build`, open `/admin/` |
| **9. Integration** | Single-process bot option, notification bridge, audit logging, security hardening, settings secrecy | Full bot → simulate → dashboard order check |
| **10. Deployment** | Dockerfile (dashboard build + Python), Compose with Postgres/Redis/API/bot/Nginx, entrypoint migrate+seed, HTTP/TLS configs, pytest suite, this README | `docker compose up -d --build` |

---

## Production checklist

- [ ] `ENVIRONMENT=production`, `DEBUG=false`.
- [ ] Strong unique `SECRET_KEY`; rotate if leaked.
- [ ] Change seeded admin password; create per-person admin accounts as needed.
- [ ] `DATABASE_URL` points at PostgreSQL; backups scheduled (`pg_dump`).
- [ ] `REDIS_ENABLED=true` in multi-instance deployments.
- [ ] Run `alembic upgrade head` on every deploy (automatic in the container).
- [ ] `PUBLIC_BASE_URL`, `ABA_RETURN_URL`, `ABA_CONTINUE_URL`, `ABA_WEBHOOK_URL` are public **HTTPS** URLs.
- [ ] ABA webhook URL registered in the PayWay portal.
- [ ] `ABA_ENABLED=true` only with real credentials; never enable dev simulation in production.
- [ ] TLS certificates installed; HTTP redirects to HTTPS; HSTS enabled.
- [ ] Firewall: expose only 80/443; keep PostgreSQL/Redis on the internal network.
- [ ] Persistent volumes for PostgreSQL and uploads; off-site backup for both.
- [ ] Log aggregation and alerting for `Unhandled error`, `ABA verify failed`, amount/currency mismatches.
- [ ] `ADMIN_TELEGRAM_IDS` set so cancellations/failures reach a human.
- [ ] Verify the full sandbox flow: create order → pay with ABA sandbox → webhook → dashboard shows paid, stock reduced once.

---

## Troubleshooting

**`No module named backend`**
Run commands from the `smartshop_bot/` directory, or use `python3 -m ...` / set `PYTHONPATH=.`.

**Dashboard shows a blank page under `/admin/`**
Rebuild with `pnpm build` (Vite base is `/admin/` in production). Make sure `admin_dashboard/dist/index.html` exists before starting the API, or restart the API after building.

**`Simulation is disabled`**
Expected when `ENVIRONMENT=production` or `ABA_ENABLED=true`. Use real payments in that mode.

**Login redirects back to the login page**
The JWT may have expired or `SECRET_KEY` changed after the token was issued. Sign in again.

**ABA verification returns `PENDING` / `VERIFY_ERROR`**
Check credentials, `ABA_ENV`, base URL and network access. `VERIFY_ERROR` means the provider call failed; the order stays pending and can be retried from the dashboard.

**`alembic upgrade head` cannot connect**
Wait for PostgreSQL, or check `DATABASE_URL` formatting (`postgresql+asyncpg://user:pass@host:5432/db`).

**pnpm install warns about ignored build scripts**
This project pins `allowBuilds: esbuild: true` in `pnpm-workspace.yaml`. On older pnpm versions use `pnpm install --allow-build=esbuild`.
