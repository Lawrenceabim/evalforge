# EvalForge API (and, with RUN_WORKER=true, the worker too).
# uv installs the Python version pinned in .python-version, so the image matches local dev.
FROM debian:bookworm-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_INSTALL_DIR=/python \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies first, so code changes don't reinstall every package.
COPY pyproject.toml uv.lock .python-version* ./
RUN uv sync --locked --no-dev --no-install-project

COPY . .
RUN uv sync --locked --no-dev

RUN useradd --create-home app
USER app
ENV PATH="/app/.venv/bin:$PATH"

# Migrate, then serve. Render sets $PORT; --proxy-headers trusts its load balancer.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn evalforge.main:create_app --factory --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
