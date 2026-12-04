FROM python:3.12-alpine

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/

RUN pip install --no-cache-dir --no-build-isolation --no-deps . \
    && adduser -D -u 10001 mcpuser

USER mcpuser

ENTRYPOINT ["python3", "-m", "vidleaf_mcp", "serve"]
