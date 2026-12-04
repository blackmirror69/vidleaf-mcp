FROM python:3.12-alpine

LABEL org.opencontainers.image.source="https://github.com/blackmirror69/vidleaf-mcp"
LABEL org.opencontainers.image.description="Vidleaf MCP Server & CLI — read timestamped Bilibili, YouTube, Douyin, Xiaohongshu, Facebook, and X video transcripts."
LABEL org.opencontainers.image.licenses="MIT"
LABEL io.modelcontextprotocol.server.name="io.github.blackmirror69/vidleaf-mcp"

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/

RUN pip install --no-cache-dir --no-build-isolation --no-deps . \
    && adduser -D -u 10001 mcpuser

USER mcpuser

ENTRYPOINT ["python3", "-m", "vidleaf_mcp", "serve"]
