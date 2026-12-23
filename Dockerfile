FROM python:3.14-slim AS dependencies
COPY --from=ghcr.io/astral-sh/uv:0.13.17 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

FROM python:3.14-slim
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" \
    RJ_DATA_DIR=/data \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY --from=dependencies /app/.venv /app/.venv
COPY assets/ assets/
COPY images/ images/
COPY gallery/ gallery/
COPY manage.py start.sh ./
RUN install -d -m 700 -o 10001 -g 10001 /data
USER 10001:10001
EXPOSE 8000
CMD ["sh", "start.sh"]
