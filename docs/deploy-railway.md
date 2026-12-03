# Deploy SmartShop to Railway (PaaS)

This is the recommended PaaS path when you do not want to manage a VPS.

Railway runs the API and the Telegram bot in **one container** (`BOT_ENABLED=true`), because the bot reads the KHQR PNG from the same local storage the API writes. PostgreSQL is a managed Railway database, and a Railway volume persists product images and QR files.

> **Cost note:** Railway is usage-based (Hobby plan starts at $5/month of included usage). A small shop usually fits in roughly $5–10/month for the app, PostgreSQL and 1 GB volume. Exact prices are shown in Railway before you deploy.

---

## 0. Prerequisites

- A GitHub account (Railway deploys from a repository).
- A Telegram bot token from [@BotFather](https://t.me/BotFather).
- ABA PayWay **production** merchant ID + API key (you said these are ready).
- A strong admin password and a generated `SECRET_KEY`.

Generate the secret locally:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 1. Push the project to GitHub

From the project directory:

```bash
cd /data/user/0/com.termux/files/home/projects/smartshop_bot

git init
git add .
git commit -m "SmartShop production deployment"

git branch -M main
# Create an empty repository on github.com first (private is fine), then:
git remote add origin https://github.com/YOUR_USERNAME/smartshop.git
git push -u origin main
```

`.env`, `data/`, `uploads/` and built assets are ignored. The Docker image builds the dashboard automatically.

> If `git push` asks for a password, use a GitHub **personal access token** (classic or fine-grained with `Contents: write`), not your account password.

---

## 2. Create the Railway project

1. Sign in at <https://railway.app> with GitHub.
2. **New Project → Deploy from GitHub repo** → choose `smartshop`.
3. Railway detects `railway.json` / `Dockerfile` and starts building.
4. The first build can fail until variables are set — that is expected. Continue below, then redeploy.

### Add PostgreSQL

In the project canvas:

1. **+ New → Database → PostgreSQL**.
2. Open the web service → **Variables → New Variable → Add Reference**:
   - Name: `DATABASE_URL`
   - Value: select the PostgreSQL service → `DATABASE_URL`.

The application normalises `postgresql://` to `postgresql+asyncpg://` automatically.

### Add the uploads volume

1. Open the web service → **Settings → Volumes**.
2. **New Volume**, mount path: `/app/uploads`.
3. Redeploy after creating it.

Product images and KHQR PNGs now survive redeploys. Without this, files are lost on every deploy.

---

## 3. Environment variables

Set these on the **web service** (Variables → Raw Editor is fastest). Replace every `<...>` value.

```dotenv
# --- Runtime ---
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
SECRET_KEY=<paste the generated 48+ char secret>
ADMIN_EMAIL=admin@your-domain.com
ADMIN_PASSWORD=<strong admin password>
ADMIN_NAME=Store Administrator
CORS_ORIGINS=https://<your-service>.up.railway.app
PUBLIC_BASE_URL=https://<your-service>.up.railway.app

# --- Database (reference from the PostgreSQL service) ---
DATABASE_URL=${{Postgres.DATABASE_URL}}

# --- Telegram ---
BOT_ENABLED=true
BOT_TOKEN=<bot token from BotFather>
BOT_USERNAME=YourShopBot
ADMIN_TELEGRAM_IDS=<your numeric Telegram ID, comma separated>

# --- Store ---
STORE_NAME=SmartShop
STORE_CURRENCY=USD
KHR_EXCHANGE_RATE=4100
DELIVERY_FEE_USD=1.50

# --- ABA PayWay PRODUCTION ---
ABA_ENABLED=true
ABA_ENV=production
ABA_MERCHANT_ID=<production merchant id>
ABA_API_KEY=<production api key>
ABA_BASE_URL=https://checkout.payway.com.kh
ABA_PAYMENT_OPTION=abapay_khqr
ABA_QR_LIFETIME_MINUTES=15
ABA_RETURN_URL=https://<your-service>.up.railway.app/api/webhooks/aba/return
ABA_CONTINUE_URL=https://<your-service>.up.railway.app/api/webhooks/aba/return
ABA_WEBHOOK_URL=https://<your-service>.up.railway.app/api/webhooks/aba/payway
ABA_POLL_INTERVAL=10

# --- Storage / infrastructure ---
UPLOAD_DIR=/app/uploads
MAX_UPLOAD_MB=5
REDIS_ENABLED=false
```

Notes:

- **Do not** set `PORT`; Railway injects it and the container listens on it.
- **Do not** add `BOT_ENABLED=true` in a second service; keep **one replica** so the bot and expiry loop run once.
- `DATABASE_URL` reference syntax must match your database service name (often `Postgres`). You can also copy the database's `DATABASE_URL` value directly.
- Use production ABA credentials only after the sandbox/domain flow is validated.

---

## 4. Generate the public HTTPS domain

1. Web service → **Settings → Networking → Generate Domain**.
2. Railway gives you something like `smartshop-production.up.railway.app`.
3. Put that host into `PUBLIC_BASE_URL`, `CORS_ORIGINS` and all three `ABA_*_URL` variables.
4. Redeploy so the new URLs are used.

A custom domain is optional: **Networking → Custom Domain**, add a CNAME at your DNS provider. Railway issues TLS automatically. You can start with the Railway subdomain and add a branded domain later.

---

## 5. First deploy and verification

Watch **Deployments → Logs**. A healthy boot looks like:

```
Running database migrations...
Seeding default data (idempotent)...
Seed complete. Admin: admin@your-domain.com
Database ready (postgresql)
Telegram bot polling started
...
Uvicorn running on http://0.0.0.0:<PORT>
```

Verify:

```bash
curl https://<your-service>.up.railway.app/api/health
# {"status":"ok", ...}
```

Then open:

- Dashboard: `https://<your-service>.up.railway.app/admin/`
- Login: your `ADMIN_EMAIL` / `ADMIN_PASSWORD`
- Docs: `https://<your-service>.up.railway.app/api/docs`

In the bot, send `/start`, add a product to the cart and complete checkout. A real KHQR should appear.

### Register the ABA webhook

In the ABA PayWay merchant portal, set the callback/webhook URL to:

```
https://<your-service>.up.railway.app/api/webhooks/aba/payway
```

Make a small live test payment, then confirm in the dashboard:

- Payment status becomes `paid`.
- Order becomes `confirmed`.
- Stock is reduced exactly once.
- Customer receives the confirmation notification.

If ABA cannot reach the URL, verify the Railway domain is public and uses HTTPS.

---

## 6. Post-deploy checklist

- [ ] `/api/health` returns 200 over HTTPS.
- [ ] Admin login works; seeded password changed to a strong one **before** going live.
- [ ] Volume mounted at `/app/uploads`; upload a product image, redeploy, confirm it still loads.
- [ ] `BOT_ENABLED=true`, bot responds to `/start`.
- [ ] `ADMIN_TELEGRAM_IDS` receives a test alert (cancel an order).
- [ ] ABA sandbox/production test payment settles and stock changes once.
- [ ] ABA webhook registered with the exact public URL.
- [ ] No secrets in GitHub; `.env` is ignored.
- [ ] Database backups configured (Railway dashboard or scheduled `pg_dump`).
- [ ] Keep replicas at 1. If you later need multiple API replicas, move the bot to its own service and use object storage for uploads (see below).

---

## 7. Scaling beyond one instance (later)

The current PaaS layout runs one web+bot container with one volume, which is correct for a single shop. If you outgrow it:

1. Run the bot as a separate Railway service with `BOT_ENABLED=false` and command `python -m bot.main`, and make it wait until the web service is healthy.
2. Replace local `uploads/` with S3/R2 object storage so QR images and product images are shared.
3. Set `REDIS_ENABLED=true` and add a Redis service for shared rate limiting.
4. Keep exactly one bot replica (Telegram polling cannot run twice on the same token).

---

## 8. Troubleshooting

| Symptom | Fix |
| --- | --- |
| Build fails at `pnpm install` | The Docker builder uses the committed `pnpm-lock.yaml`; redeploy. Check build logs for the failing step. |
| Deploy healthy but domain returns 502 | The app is not listening on Railway's `PORT`. Do not hardcode `8000`; redeploy the current Dockerfile. |
| `Permission denied` writing `/app/uploads` | The entrypoint normally fixes volume ownership. If you customised the image, set `RAILWAY_RUN_UID=0`. |
| Migrations fail / retry loop | `DATABASE_URL` reference is wrong or PostgreSQL is still provisioning. Check the variable resolves to the database service. |
| Bot silent | `BOT_ENABLED=true`, valid `BOT_TOKEN`, only one replica, and check logs for `Bot @... is starting (polling)`. |
| Admin password does not change after editing env | Seeding only creates the admin if none exists. Change the password in the dashboard/API, or reset it in the database. |
| Images disappear after deploy | Volume missing or mounted at the wrong path; it must be `/app/uploads`. |
| ABA webhook never arrives | URL must be public HTTPS and registered in the PayWay portal; check Railway logs for `POST /api/webhooks/aba/payway`. |
| `Simulation is disabled` | Correct: production/ABA-enabled mode blocks dev simulation. Use real payments. |

---

## Alternative PaaS options

The same Docker image works on **Render** (Docker web service + persistent disk mounted at `/app/uploads` + managed PostgreSQL) and **Fly.io** (one machine with a volume + `fly secrets`). Both need the same environment variables and a single bot replica. Railway is recommended here because it supports a Dockerfile, managed Postgres, a persistent volume and a public HTTPS domain in one place with the least setup.
