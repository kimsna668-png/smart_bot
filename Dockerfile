# syntax=docker/dockerfile:1

# ---------------------------------------------------------------
# Stage 1 - build the React admin dashboard
# ---------------------------------------------------------------
FROM node:22-alpine AS dashboard
RUN corepack enable && corepack prepare pnpm@12.9.0 --activate
WORKDIR /web
COPY admin_dashboard/package.json admin_dashboard/pnpm-lock.yaml admin_dashboard/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY admin_dashboard/ ./
# The dashboard is built with base "/admin/" so it can be served by FastAPI.
RUN pnpm build

# ---------------------------------------------------------------
# Stage 2 - Python runtime (API + bot share this image)
# ---------------------------------------------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl tini gosu \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=dashboard /web/dist ./admin_dashboard/dist

RUN mkdir -p data uploads \
    && chmod +x docker/entrypoint.sh \
    && useradd --create-home --shell /bin/sh app \
    && chown -R app:app /app

# The entrypoint starts as root only to fix ownership of a mounted volume
# (Railway/Render mount disks as root), then drops to the "app" user.
EXPOSE 8000

ENTRYPOINT ["/usr/bin/tini", "--", "docker/entrypoint.sh"]
CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips '*'"]
