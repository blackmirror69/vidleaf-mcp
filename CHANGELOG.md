# Changelog

All notable changes to `vidleaf-mcp` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-12-07

### Added
- **Mobile `bilibili://` deep-link & `h5awaken` unwrapping**: Both Python and Node.js parsers now normalize `bilibili://video/<BV|av|aid>` mobile deep links (including base64 `h5awaken` `open_app_url` episode `?p=` and millisecond `start_progress` timestamps up to 8,192 characters).
- **Schemeless bare domain URL extraction**: Automatically repairs bare video links missing `https://` (such as `bilibili.com/video/BV1GJ411x7h7?p=2`, `youtu.be/...`, `b23.tv/...`, `v.douyin.com/...`, `vm.tiktok.com/...`, `vimeo.com/...`) while preserving episode and timestamp query parameters.
- Synced 6-locale dedicated tool links (TikTok, Vimeo, YouTube Shorts, Video Subtitle Translator, Bilibili Video Summarizer, English Douyin/RedNote extractors, Bilibili SRT guide, and 100 full CC BY lecture transcripts across 6 languages).

### Fixed
- **CJK-glued `BV`/`av` extraction in Python 3**: Replaced Unicode `\b` word boundaries in `src/vidleaf_mcp/urls.py` with ASCII-alphanumeric lookarounds so Chinese prompts without spaces (e.g. `"帮我读这个BV1GJ411x7h7视频"` or `"看下BV1GJ411x7h7?p=3第三集"`) extract cleanly in both Python and Node.js.
- **Glued CJK / Markdown bracket URL stopping**: Excluded `[` and `]` from `https?://` token scanning so mobile share copy and Markdown links with glued Chinese text or brackets never leak trailing characters into extracted URLs.

## [1.1.1] - 2026-12-05

### Added
- **Official PyPI short package name (`vidleaf-mcp`)**: Published `vidleaf-mcp` on [PyPI](https://pypi.org/project/vidleaf-mcp/) via GitHub OIDC Trusted Publishing (`uvx vidleaf-mcp` / `pip install vidleaf-mcp`), and added the `pypi` package entry alongside `.mcpb` in `server.json` for the Official MCP Registry.
- Hardened `.github/workflows/publish.yml` to isolate Python `.whl`/`.tar.gz` and npm `.tgz` build artifacts, sequence Official MCP Registry publishing after PyPI upload, and normalize `package.json` `bin` entries.

## [1.1.0] - 2026-12-05

### Added
- **TikTok & Vimeo platform support (8 platforms total)**: `extract_video_url` / `extractVideoUrl` and `detect_platform` / `detectPlatform` in both Python and Node.js now recognize public TikTok links (`tiktok.com/@.../video/...`, `vm.tiktok.com`, `vt.tiktok.com`), public Vimeo links (`vimeo.com/<id>`, `player.vimeo.com/video/<id>`), and expanded Bilibili/Xiaohongshu short hosts (`biliintl.com`, `bili.im`, `rednote.com`, `xhslink.cn`).
- Updated `vidleaf://capabilities` MCP resource, server instructions, and TDQS tool schemas (`js/tools.json` + `src/vidleaf_mcp/tools.py`) to expose all 8 supported platforms (`youtube`, `bilibili`, `tiktok`, `vimeo`, `facebook`, `douyin`, `xiaohongshu`, `x`).
- Added `CHANGELOG.md` and `SECURITY.md` documentation.

### Fixed
- Replaced the private `ghcr.io` container example in `README.md` and `README.zh-CN.md` with the public 1-click Claude Desktop `.mcpb` bundle (`vidleaf-mcp.mcpb`) and zero-auth GitHub source `docker build` instructions.
- Synced official Vidleaf web tool links (93 CC BY lecture transcripts across 6 languages, Facebook/X extractors, MP4/meeting transcription, browser-local SRT/VTT converter, and 1-on-1 tool alternatives).

## [1.0.0] - 2026-12-04

### Added
- Initial dual-runtime release (Python `>=3.10` and Node.js `>=18` ESM, zero external runtime dependencies).
- MCP JSON-RPC 2.0 `stdio` server (`2025-06-18`, `2025-03-26`, `2024-11-05`) with `structuredContent`, `outputSchema`, and MCP tool annotations.
- Three disjoint MCP tools: `read_video_transcript`, `search_video_transcript`, and `build_vidleaf_open_link`, plus `vidleaf-mcp` / `vidleaf` CLI subcommands (`read`, `search`, `open`, `serve`).
- Published `io.github.blackmirror69/vidleaf-mcp` to the Official MCP Registry with Claude Desktop `.mcpb` bundle.
