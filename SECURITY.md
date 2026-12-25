# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `1.5.x` | Yes |
| `1.4.x` | Yes |
| `<= 1.3.x` | Upgrade to `1.5.0+` |

## Security Architecture

- **Zero external runtime dependencies**: Both the Python (`>=3.10`) and Node.js (`>=18`) implementations rely exclusively on built-in standard libraries, eliminating third-party supply-chain risk.
- **Read-only anonymous default**: `vidleaf-mcp` communicates over HTTPS exclusively with `https://vidleaf.app` (unless overridden via `VIDLEAF_BASE_URL`), requires no API keys for reading existing platform captions, and never initiates paid speech-to-text processing automatically.
- **Non-root container execution**: The included `Dockerfile` runs as an unprivileged user (`uid 10001`).

## Reporting a Vulnerability

Please do not report security vulnerabilities via public GitHub issues. Email details and reproduction steps to **support@vidleaf.app** with `[SECURITY] vidleaf-mcp` in the subject line. We acknowledge reports within 48 hours.
