FROM astral/uv:python3.13-trixie-slim AS deps


ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=backend-services/user-service/pyproject.toml,target=/app/pyproject.toml \
    --mount=type=bind,source=backend-services/user-service/uv.lock,target=/app/uv.lock \
    uv sync --locked --no-install-project

FROM scratch AS source


COPY backend-services/user-service/src/ /app/src/


FROM python:3.13-slim-trixie


RUN groupadd --system --gid 999 app \
 && useradd --system --gid 999 --uid 999 --create-home app

COPY --from=deps --chown=app:app /app/.venv /app/.venv
COPY --from=source --chown=app:app /app/src /app/src

COPY --chown=app:app backend-services/user-service/alembic.ini /app/alembic.ini

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src

USER app

WORKDIR /app
