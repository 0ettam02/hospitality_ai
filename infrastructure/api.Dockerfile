FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /usr/local/bin/uv
ENV PYTHONPATH=/srv/apps/api PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/srv/.venv/bin:$PATH"
WORKDIR /srv
COPY pyproject.toml .python-version uv.lock* ./
ARG INSTALL_OPTIMIZER=false
RUN set -e; if [ ! -f uv.lock ]; then uv lock; fi; \
    if [ "$INSTALL_OPTIMIZER" = true ]; then set -- --extra optimizer; fi; \
    uv sync --locked --no-install-project "$@"
COPY alembic.ini .
COPY apps/api apps/api
COPY scripts scripts
RUN --network=none pytest -q && python scripts/proof.py
RUN --network=none if [ "$INSTALL_OPTIMIZER" = true ]; then set -- --extra optimizer; fi; \
    uv sync --offline --locked --no-dev --no-install-project "$@"

FROM python:3.12-slim
ENV PYTHONPATH=/srv/apps/api PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/srv/.venv/bin:$PATH"
WORKDIR /srv
COPY --from=build /srv/ /srv/
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
