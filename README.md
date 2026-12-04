# Vidleaf MCP Server & CLI (`vidleaf-mcp`)

<!-- mcp-name: io.github.blackmirror69/vidleaf-mcp -->

[![Glama Score](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp/badges/score.svg)](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Vidleaf](https://img.shields.io/badge/Web_Reader-vidleaf.app-0f766e)](https://vidleaf.app/en/)

**[English](README.md)** · **[简体中文](README.zh-CN.md)**

Zero-dependency **Model Context Protocol (MCP) server and CLI** for reading timestamped transcripts, searching exact quotes, and opening deep-reading sessions from **YouTube, Bilibili, Facebook (Videos & Reels), Douyin, Xiaohongshu (RedNote), and X (Twitter)** via **[Vidleaf](https://vidleaf.app/en/)**.

Most LLM chat apps cannot natively read **Bilibili subtitles** (BV IDs, `b23.tv`, multi-part `?p=` courses, Bangumi), parse **Douyin / Xiaohongshu mobile share copy**, or safely fall back when a video has **no captions**. `vidleaf-mcp` bridges that gap in **Claude Desktop, Cursor, Cherry Studio, Windsurf, Cline, ChatGPT / Codex, and terminal workflows** with zero API keys required for caption reading.

---

## Why `vidleaf-mcp`?

- **6 Video Platforms, 1 Unified Schema**: Works across [YouTube](https://vidleaf.app/en/youtube-transcript), [Bilibili](https://vidleaf.app/en/bilibili-transcript) (`BV...`, `b23.tv`, `?p=N`, Bangumi & Courses), Facebook Videos/Reels (`fb.watch`), [Douyin](https://vidleaf.app/zh/douyin-transcript), [Xiaohongshu](https://vidleaf.app/zh/xiaohongshu-transcript), and X (`x.com` / `twitter.com`).
- **Free Anonymous Caption Reading**: Existing official or auto-generated subtitles load immediately with `[MM:SS]` timestamps—no API key, no browser extension, and no login required.
- **Safe No-Caption Fallback (`vidleaf.app/open?url=...`)**: Never triggers surprise audio billing. When a video has zero captions (such as hard-subtitled clips or raw recordings), `vidleaf-mcp` returns `status: "asr_confirmation_required"` with a one-click `https://vidleaf.app/open?url=...` link so you can inspect duration and confirm [speech-to-text transcription](https://vidleaf.app/en/guides/youtube-transcript-without-captions) or [podcast speaker diarization](https://vidleaf.app/en/guides/youtube-podcast-transcription) in the browser.
- **Zero Runtime Dependencies**: Pure standard library in both Python (`>=3.10`, `uvx` / `pipx`) and Node.js (`>=18`, `npx`).

---

## Quick Setup (Claude Desktop / Cursor / Cherry Studio / Windsurf)

### Option A: `npx` (Node.js — zero install directly from GitHub or npm)

```json
{
  "mcpServers": {
    "vidleaf": {
      "command": "npx",
      "args": ["-y", "github:blackmirror69/vidleaf-mcp"]
    }
  }
}
```

### Option B: `uvx` (Python — zero install directly from GitHub or PyPI)

```json
{
  "mcpServers": {
    "vidleaf": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/blackmirror69/vidleaf-mcp", "vidleaf-mcp"]
    }
  }
}
```

### Option C: Docker / OCI (`ghcr.io` — Official MCP Registry package)

```json
{
  "mcpServers": {
    "vidleaf": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "ghcr.io/blackmirror69/vidleaf-mcp:1.0.0"]
    }
  }
}
```

> **Optional environment variable**: Set `VIDLEAF_SESSION_COOKIE` to your `vsub_session` value only if you want MCP reads saved to your personal Vidleaf reading history. Leave unset for free anonymous reading.

### Cherry Studio / Claude Code / Codex CLI

- **Claude Code**: `claude mcp add vidleaf -- npx -y github:blackmirror69/vidleaf-mcp`
- **Cherry Studio**: Settings → MCP Servers → Add Server → Type `STDIO`, Command `npx`, Args `-y github:blackmirror69/vidleaf-mcp`.

---

## MCP Tools Exposed

| Tool | Purpose | Network |
| :--- | :--- | :--- |
| `read_video_transcript` | Fetch paginated `[MM:SS]` subtitle cues (`timestamped`, `markdown`, `srt`, or `plain`), track list, and Vidleaf deep-reader links (`open_url`, `summary_open_url`). | Read-only (`vidleaf.app`) |
| `search_video_transcript` | Search 1–10 exact phrases or keywords inside a video's captions and return timestamped matches with surrounding context lines—ideal for 2-hour lectures without filling context windows. | Read-only (`vidleaf.app`) |
| `build_vidleaf_open_link` | Deterministically extract a clean video URL from mobile share text and build `https://vidleaf.app/open?url=...` (`goal="transcript"` or `"summary"`), domain-swap shortcuts, and Markdown citations. | Offline (`openWorldHint: false`) |

---

## CLI Usage

Both the Python (`pip install vidleaf-mcp`) and Node (`npm install -g vidleaf-mcp`) packages install `vidleaf-mcp` and `vidleaf` CLI commands:

```bash
# 1. Read timestamped transcript (YouTube, Bilibili BV ID, or mobile share copy)
vidleaf-mcp read "https://www.bilibili.com/video/BV1GJ411x7h7" --lang zh --format markdown
vidleaf-mcp read "https://www.youtube.com/watch?v=UF8uR6Z6KLc" --limit 100

# 2. Search exact quotes inside a long lecture without dumping all captions
vidleaf-mcp search "https://www.youtube.com/watch?v=UF8uR6Z6KLc" "connect the dots" "stay hungry"

# 3. Unwrap Douyin / Xiaohongshu / Bilibili share text into a direct Vidleaf reader or summary URL
vidleaf-mcp open "7.43 复制打开抖音看看 https://v.douyin.com/iYxxxxxx/" --goal summary --locale zh
```

---

## Try Online & Quality Score (Glama MCP)

You can inspect tool schemas, audit security & Tool Definition Quality Scores (TDQS), and test `vidleaf-mcp` directly in your browser before installing via our **[Glama MCP Server listing](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)**:

- Browse all tool definitions, input/output JSON schemas, and quality ratings on [glama.ai/mcp/servers/blackmirror69/vidleaf-mcp](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp).
- Test live tool calls online using the [Glama MCP Inspector](https://glama.ai/mcp/inspector).

---

## Official Vidleaf Web Tools & Documentation

- **Web Workspaces (6 Languages)**: [English](https://vidleaf.app/en/) · [简体中文](https://vidleaf.app/) · [Español](https://vidleaf.app/es/) · [日本語](https://vidleaf.app/ja/) · [Português (BR)](https://vidleaf.app/pt-BR/) · [繁體中文](https://vidleaf.app/zh-Hant/)
- **Dedicated Platform Extractors**: [YouTube Transcript Extractor](https://vidleaf.app/en/youtube-transcript) · [YouTube Video Summarizer](https://vidleaf.app/en/youtube-summary) · [Bilibili Subtitle Extractor](https://vidleaf.app/en/bilibili-transcript) · [B站字幕提取](https://vidleaf.app/zh/bilibili-transcript) · [抖音视频转文字](https://vidleaf.app/zh/douyin-transcript) · [小红书视频转文字](https://vidleaf.app/zh/xiaohongshu-transcript)
- **Research & Audio Guides**: [Transcripts Without Captions](https://vidleaf.app/en/guides/youtube-transcript-without-captions) · [Podcast Speaker Labels](https://vidleaf.app/en/guides/youtube-podcast-transcription) · [Public CC BY Lecture Archive (72 Transcripts)](https://vidleaf.app/en/transcripts/)
- **Browser Companion Scripts**: [blackmirror69/vidleaf-open](https://github.com/blackmirror69/vidleaf-open) (Bookmarklet, Userscript & Obsidian Citation Templates)

## License

Released under the [MIT License](LICENSE).
