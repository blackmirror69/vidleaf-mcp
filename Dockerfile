FROM python:3.12-alpine

LABEL org.opencontainers.image.source="https://github.com/blackmirror69/vidleaf-mcp"
LABEL org.opencontainers.image.description="Vidleaf MCP Server & CLI — read timestamped transcripts across 14 video & podcast platforms (YouTube, Bilibili, TikTok, Vimeo, Douyin, Xiaohongshu, Facebook, X, Xiaoyuzhou, Ximalaya, Apple Podcasts, Podcast RSS, Toutiao/Xigua, and CCTV)."
LABEL org.opencontainers.image.licenses="MIT"
LABEL io.modelcontextprotocol.server.name="io.github.blackmirror69/vidleaf-mcp"

WORKDIR /app
ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1

COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/

RUN adduser -D -u 10001 mcpuser

USER mcpuser

ENTRYPOINT ["python3", "-m", "vidleaf_mcp", "serve"]
