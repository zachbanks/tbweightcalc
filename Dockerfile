# syntax=docker/dockerfile:1
# One image: FastAPI serves the API and the built web app (ADR 0005).

# ---------------------------------------------------------------------------
# 1. Web app: static files in /web/dist (platform-independent, so build natively)
# ---------------------------------------------------------------------------
FROM --platform=$BUILDPLATFORM node:24-slim AS web
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0
RUN npm install -g corepack@latest && corepack enable
WORKDIR /web
COPY web/package.json web/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY web/ ./
RUN pnpm build

# ---------------------------------------------------------------------------
# 2. Python venv with the package and the api extra, from uv.lock
# ---------------------------------------------------------------------------
FROM python:3.13-slim AS venv
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=/usr/local/bin/python3.13 \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /src
# Dependencies first so code changes do not invalidate this layer.
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --frozen --no-dev --extra api --no-install-project
COPY tbweightcalc/ tbweightcalc/
RUN uv sync --frozen --no-dev --extra api --no-editable

# ---------------------------------------------------------------------------
# 3. Runtime
# ---------------------------------------------------------------------------
FROM python:3.13-slim
LABEL org.opencontainers.image.source="https://github.com/zachbanks/tbweightcalc" \
      org.opencontainers.image.description="Tactical Barbell Max Strength calculator: API + web app" \
      org.opencontainers.image.licenses="MIT"

RUN useradd --uid 10001 --user-group --no-create-home --home-dir /data --shell /usr/sbin/nologin app \
    && mkdir -p /data \
    && chown app:app /data

COPY --from=venv /opt/venv /opt/venv
COPY --from=web /web/dist /app/web

ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/data \
    WEB_DIST=/app/web \
    AUTH_MODE=single \
    TRUSTED_PROXIES=127.0.0.1

USER app
WORKDIR /data
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4)"]

# --no-proxy-headers: uvicorn would otherwise replace the peer address with
# X-Forwarded-For for requests from 127.0.0.1. AUTH_MODE=tailscale must see
# the real peer (tailscale serve on 127.0.0.1) to trust the identity headers.
CMD ["uvicorn", "tbweightcalc.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]
