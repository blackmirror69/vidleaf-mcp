# Vidleaf MCP Server & CLI (`vidleaf-mcp`)

<!-- mcp-name: io.github.blackmirror69/vidleaf-mcp -->

[![PyPI](https://img.shields.io/pypi/v/vidleaf-mcp?color=0f766e)](https://pypi.org/project/vidleaf-mcp/)
[![npm](https://img.shields.io/npm/v/vidleaf-mcp?color=0f766e)](https://www.npmjs.com/package/vidleaf-mcp)
[![Glama Score](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp/badges/score.svg)](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Vidleaf](https://img.shields.io/badge/Web_Reader-vidleaf.app-0f766e)](https://vidleaf.app/en/)

**[English](README.md)** · **[简体中文](README.zh-CN.md)** · **[Changelog](CHANGELOG.md)**

Zero-dependency **Model Context Protocol (MCP) server and CLI** for reading timestamped transcripts, searching exact quotes, and opening deep-reading sessions across **14 video and podcast platforms** — **YouTube, Bilibili, TikTok, Vimeo, Facebook (Videos & Reels), Douyin, Xiaohongshu (RedNote), X (Twitter), Xiaoyuzhou, Ximalaya, Apple Podcasts, public Podcast RSS, Toutiao / Xigua Video, and CCTV** — via **[Vidleaf](https://vidleaf.app/en/)**.

Most LLM chat apps cannot natively read **Bilibili multi-part `?p=` courses & Bangumi**, load **Podcasting 2.0 `<podcast:transcript>` RSS episodes**, unwrap **Apple Podcasts / Xiaoyuzhou / Douyin / Xiaohongshu mobile share copy** and single-hop interstitial redirectors (`security.feishu.cn/link/safety`, `link.zhihu.com`, `weibo.cn/sinaurl`, `google.com/url`, etc.), or safely hand off when an episode has **no captions**. `vidleaf-mcp` bridges that gap in **Claude Desktop, Cursor, Cherry Studio, Windsurf, Cline, ChatGPT / Codex, and terminal workflows** with zero API keys required for caption reading.

---

## Why `vidleaf-mcp`?

- **14 Video & Podcast Platforms, 1 Unified Schema**: Works across [YouTube](https://vidleaf.app/en/youtube-transcript) (including [YouTube Shorts](https://vidleaf.app/en/youtube-shorts-transcript), bare `youtube.com/<id>`, and `filmot.com` video wrappers), [Bilibili](https://vidleaf.app/en/bilibili-transcript) (strict `BV1...` including CJK-glued and `BV1...https://...` IDs, `bilibili://video/`, `bilibili://bangumi/season/ep...`, `biliintl://video/`, `b23.tv`, `?p=N`, Bangumi, Courses, and `downsub.com` / `savesubs.com` / `bilibilivideosdownloader.com` wrapper unwrapping while filtering non-video `t.bilibili.com` & `/opus/` dynamic posts), [Apple Podcasts](https://vidleaf.app/en/apple-podcasts-transcript) (preserving UTF-8/CJK show slugs before `?i=<episode>`), [Xiaoyuzhou](https://vidleaf.app/en/xiaoyuzhou-transcript) (`xiaoyuzhoufm.com/episode/<hex>`), [Ximalaya](https://vidleaf.app/en/ximalaya-transcript) (`ximalaya.com` tracks, `/m-revision/` & `/mobile-playpage/track/` mobile shares, `/gatekeeper/podcast-share/sound/<id>` & `xima.tv`), [public Podcast RSS](https://vidleaf.app/en/podcast-transcript) (`feeds.*`, `rss.*`, `.rss`/`.xml`, `anchor.fm`, `api.substack.com`, `omnycontent.com`, `ximalaya.com/album/<id>.xml`, `#vidleaf_ep=`), [Xigua Video & Toutiao](https://vidleaf.app/en/xigua-video-transcript) (`ixigua.com`, `v.ixigua.com`, `toutiao.com/video/`, `m.toutiao.com/is/`), [CCTV / CNTV](https://vidleaf.app/en/cctv-video-transcript) (`*.cctv.com`, `*.cctv.cn`, `*.cntv.cn` `VIDE`, `ARTI`, `?guid=`), [TikTok](https://vidleaf.app/en/tiktok-video-transcript) (filtering `/tiktoklite` & `/download` app-promo links from share copy), [Vimeo](https://vidleaf.app/en/vimeo-video-transcript), [Facebook Videos/Reels](https://vidleaf.app/en/facebook-video-transcript), [Douyin](https://vidleaf.app/en/douyin-transcript) (including `jingxuan.douyin.com/m/video/`, `iesdouyin.com/xg/video/`, and CJK search paths with `modal_id`), [Xiaohongshu (RedNote)](https://vidleaf.app/en/xiaohongshu-transcript) (including locale-prefixed `/<locale>/explore|discovery/item/...` paths, `r.rednote.com/o/` short links & `www.` host typo repair), and [X / Twitter](https://vidleaf.app/en/x-video-transcript) (including `/status/<id>/mediaViewer` fullscreen links)—plus symmetric self-link unwrapping across `vidleaf.app` and `getvidleaf.com` (`/open?url=`, `#/v/...`, domain-swap & `/transcripts/...`), short-link `%C2%A0`/`%E3%80%80` encoded-space tail stripping, automatic repair for clipped schemes (`ttps://`, `://`), accidental spaces inside hostnames, and glued double-pasted links.
- **Free Caption & Podcasting 2.0 `<podcast:transcript>` Reading**: Existing platform subtitles and Podcasting 2.0 `<podcast:transcript>` tracks load immediately with `[MM:SS]` timestamps—no API key, no browser extension, and no login required.
- **Safe No-Caption Fallback (`vidleaf.app/open?url=...`)**: Never triggers surprise audio billing. When a podcast or video has zero captions, `vidleaf-mcp` returns `status: "asr_confirmation_required"` with a one-click `https://vidleaf.app/open?url=...` link so you can inspect duration and confirm [speech-to-text transcription](https://vidleaf.app/en/guides/youtube-transcript-without-captions) or [podcast speaker diarization](https://vidleaf.app/en/guides/youtube-podcast-transcription) in the browser.
- **Zero Runtime Dependencies**: Pure standard library in both Python (`>=3.10`, `uvx vidleaf-mcp`) and Node.js (`>=18`, `npx -y vidleaf-mcp` / `.mcpb`).

---

## Quick Setup (Claude Desktop / Cursor / Cherry Studio / Windsurf)

### Option A: `uvx` (PyPI short package name — zero install)

```json
{
  "mcpServers": {
    "vidleaf": {
      "command": "uvx",
      "args": ["vidleaf-mcp"]
    }
  }
}
```

*(Also installable via `pip install vidleaf-mcp` or `pipx install vidleaf-mcp` from [PyPI](https://pypi.org/project/vidleaf-mcp/).)*

### Option B: `npx` (npm short package name — zero install)

```json
{
  "mcpServers": {
    "vidleaf": {
      "command": "npx",
      "args": ["-y", "vidleaf-mcp"]
    }
  }
}
```

*(Published on [npm](https://www.npmjs.com/package/vidleaf-mcp) with GitHub OIDC provenance; also runnable from source via `npx -y github:blackmirror69/vidleaf-mcp`.)*

### Option C: Claude Desktop 1-Click Extension (`.mcpb` — Official MCP Registry bundle)

Download **[`vidleaf-mcp.mcpb`](https://github.com/blackmirror69/vidleaf-mcp/releases/latest/download/vidleaf-mcp.mcpb)** from the latest GitHub Release and open or drag it into **Claude Desktop → Settings → Extensions** (zero terminal setup).

### Option D: Docker (build locally from source, zero registry login)

```bash
docker build -t vidleaf-mcp https://github.com/blackmirror69/vidleaf-mcp.git
```

```json
{
  "mcpServers": {
    "vidleaf": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "vidleaf-mcp"]
    }
  }
}
```

> **Optional environment variables**: Set `VIDLEAF_SESSION_COOKIE` to your `vsub_session` value only if you want MCP reads saved to your personal Vidleaf reading history (leave unset for free anonymous reading). On networks where `.app` domains resolve slowly, you can optionally set `VIDLEAF_BASE_URL=https://getvidleaf.com`.

### Cherry Studio / Claude Code / Codex CLI

- **Claude Code**: `claude mcp add vidleaf -- uvx vidleaf-mcp` (or Node: `claude mcp add vidleaf -- npx -y vidleaf-mcp`)
- **Cherry Studio**: Settings → MCP Servers → Add Server → Type `STDIO`, Command `uvx`, Args `vidleaf-mcp` (or Command `npx`, Args `-y vidleaf-mcp`).

---

## MCP Tools Exposed

| Tool | Purpose | Network |
| :--- | :--- | :--- |
| `read_video_transcript` | Fetch paginated `[MM:SS]` subtitle or Podcasting 2.0 `<podcast:transcript>` cues (`timestamped`, `markdown`, `srt`, or `plain`), track list, and Vidleaf deep-reader links (`open_url`, `summary_open_url`) across all 14 platforms. | Read-only (`vidleaf.app`) |
| `search_video_transcript` | Search 1–10 exact phrases or keywords inside a video or podcast transcript and return timestamped matches with surrounding context lines and direct `reader_jump_url` Vidleaf deep-reader timestamp links—ideal for 2-hour lectures and interviews without filling context windows. | Read-only (`vidleaf.app`) |
| `build_vidleaf_open_link` | Deterministically extract a clean URL from mobile share text, `bilibili://` / `biliintl://` deep links, schemeless URLs, or single-hop redirectors (preserving existing `?t=` / `?start=` / `#t=` timestamps) and build `https://vidleaf.app/open?url=...` (`goal="transcript"` or `"summary"`), domain-swap shortcuts, and Markdown citations across all 14 platforms. | Offline (`openWorldHint: false`) |

---

## CLI Usage

Both the Python (`uvx vidleaf-mcp`) and Node (`npx -y vidleaf-mcp`) packages install `vidleaf-mcp` and `vidleaf` CLI commands:

```bash
# 1. Read timestamped transcript (YouTube, Bilibili BV ID, Podcast RSS, Vimeo, TikTok, or mobile share copy)
vidleaf-mcp read "https://www.bilibili.com/video/BV1GJ411x7h7" --lang zh --format markdown
vidleaf-mcp read "https://www.youtube.com/watch?v=UF8uR6Z6KLc" --limit 100

# 2. Search exact quotes inside a long lecture or podcast episode without dumping all captions
vidleaf-mcp search "https://www.youtube.com/watch?v=UF8uR6Z6KLc" "connect the dots" "stay hungry"

# 3. Unwrap Apple Podcasts / Xiaoyuzhou / Douyin / Bilibili share text into a direct Vidleaf reader or summary URL
vidleaf-mcp open "https://podcasts.apple.com/us/podcast/huberman-lab/id1545953110?i=1000654321000" --goal summary --locale en
```

---

## Try Online & Quality Score (Glama MCP)

You can inspect tool schemas, verify our **A-rated** Tool Definition Quality Score (TDQS), and test `vidleaf-mcp` directly in your browser before installing via our **[Glama MCP Server listing](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)** or the [Glama MCP Inspector](https://glama.ai/mcp/inspector).

---

## Official Vidleaf Web Tools & Documentation

- **Web Workspaces (6 Languages), Entity Profile & Policies**: [English](https://vidleaf.app/en/) · [简体中文](https://vidleaf.app/) · [Español](https://vidleaf.app/es/) · [日本語](https://vidleaf.app/ja/) · [Português (BR)](https://vidleaf.app/pt-BR/) · [繁體中文](https://vidleaf.app/zh-Hant/) · [About Vidleaf](https://vidleaf.app/en/about) · [Privacy Policy](https://vidleaf.app/en/privacy) · [Content Rules](https://vidleaf.app/en/content-rules)
- **Dedicated Video, Podcast & Subtitle Tools**: [YouTube Transcript Extractor](https://vidleaf.app/en/youtube-transcript) · [YouTube Shorts Transcript](https://vidleaf.app/en/youtube-shorts-transcript) · [YouTube Video Summarizer](https://vidleaf.app/en/youtube-summary) · [Audio to Text Converter](https://vidleaf.app/en/transcribe-audio-to-text) · [Bilibili Subtitle Extractor](https://vidleaf.app/en/bilibili-transcript) · [Bilibili Video Summarizer](https://vidleaf.app/en/bilibili-summary) · [Podcast Transcript Hub](https://vidleaf.app/en/podcast-transcript) · [Apple Podcasts Transcript](https://vidleaf.app/en/apple-podcasts-transcript) · [Xiaoyuzhou Podcast Transcript](https://vidleaf.app/en/xiaoyuzhou-transcript) · [Ximalaya Podcast Transcript](https://vidleaf.app/en/ximalaya-transcript) · [Xigua Video & Toutiao Transcript](https://vidleaf.app/en/xigua-video-transcript) · [CCTV Video Transcript](https://vidleaf.app/en/cctv-video-transcript) · [TikTok Video Transcript](https://vidleaf.app/en/tiktok-video-transcript) · [Vimeo Video Transcript](https://vidleaf.app/en/vimeo-video-transcript) · [Facebook Video & Reels Transcript](https://vidleaf.app/en/facebook-video-transcript) · [X (Twitter) Video Transcript](https://vidleaf.app/en/x-video-transcript) · [Video Subtitle Translator](https://vidleaf.app/en/video-subtitle-translator) · [MP4 to Text (Browser Audio Extraction)](https://vidleaf.app/en/mp4-to-text) · [Meeting Recording Transcript](https://vidleaf.app/en/meeting-recording-transcript) · [Free Local SRT/VTT Converter](https://vidleaf.app/en/srt-converter)
- **6-Locale Podcast, Ximalaya, CCTV, Bilibili & YouTube Research Hubs**:
  - **Podcast Transcript Hub**: [English](https://vidleaf.app/en/podcast-transcript) · [简体中文](https://vidleaf.app/zh/podcast-transcript) · [繁體中文](https://vidleaf.app/zh-Hant/podcast-transcript) · [Español](https://vidleaf.app/es/podcast-transcript) · [日本語](https://vidleaf.app/ja/podcast-transcript) · [Português (BR)](https://vidleaf.app/pt-BR/podcast-transcript)
  - **Ximalaya Podcast Transcript**: [English](https://vidleaf.app/en/ximalaya-transcript) · [简体中文](https://vidleaf.app/zh/ximalaya-transcript) · [繁體中文](https://vidleaf.app/zh-Hant/ximalaya-transcript) · [Español](https://vidleaf.app/es/ximalaya-transcript) · [日本語](https://vidleaf.app/ja/ximalaya-transcript) · [Português (BR)](https://vidleaf.app/pt-BR/ximalaya-transcript)
  - **CCTV Video Transcript**: [English](https://vidleaf.app/en/cctv-video-transcript) · [简体中文](https://vidleaf.app/zh/cctv-video-transcript) · [繁體中文](https://vidleaf.app/zh-Hant/cctv-video-transcript) · [Español](https://vidleaf.app/es/cctv-video-transcript) · [日本語](https://vidleaf.app/ja/cctv-video-transcript) · [Português (BR)](https://vidleaf.app/pt-BR/cctv-video-transcript)
  - **Search Bilibili Transcript Guide**: [English](https://vidleaf.app/en/guides/search-bilibili-transcript) · [简体中文](https://vidleaf.app/zh/guides/search-bilibili-transcript) · [繁體中文](https://vidleaf.app/zh-Hant/guides/search-bilibili-transcript) · [Español](https://vidleaf.app/es/guides/search-bilibili-transcript) · [日本語](https://vidleaf.app/ja/guides/search-bilibili-transcript) · [Português (BR)](https://vidleaf.app/pt-BR/guides/search-bilibili-transcript)
  - **Compare YouTube Transcript Tools Guide**: [English](https://vidleaf.app/en/guides/youtube-transcript-tools-comparison) · [简体中文](https://vidleaf.app/zh/guides/youtube-transcript-tools-comparison) · [繁體中文](https://vidleaf.app/zh-Hant/guides/youtube-transcript-tools-comparison) · [Español](https://vidleaf.app/es/guides/youtube-transcript-tools-comparison) · [日本語](https://vidleaf.app/ja/guides/youtube-transcript-tools-comparison) · [Português (BR)](https://vidleaf.app/pt-BR/guides/youtube-transcript-tools-comparison)
  - **YouTube Transcript to Markdown Research Notes**: [English](https://vidleaf.app/en/guides/youtube-transcript-to-research-notes) · [简体中文](https://vidleaf.app/zh/guides/youtube-transcript-to-research-notes) · [繁體中文](https://vidleaf.app/zh-Hant/guides/youtube-transcript-to-research-notes) · [Español](https://vidleaf.app/es/guides/youtube-transcript-to-research-notes) · [日本語](https://vidleaf.app/ja/guides/youtube-transcript-to-research-notes) · [Português (BR)](https://vidleaf.app/pt-BR/guides/youtube-transcript-to-research-notes)
  - **Bilingual Video & Study Notes Guide**: [English](https://vidleaf.app/en/guides/youtube-bilingual-notes) · [简体中文](https://vidleaf.app/zh/guides/bilingual-notes) · [繁體中文](https://vidleaf.app/zh-Hant/guides/bilingual-notes) · [Español](https://vidleaf.app/es/guides/youtube-bilingual-notes) · [日本語](https://vidleaf.app/ja/guides/youtube-bilingual-notes) · [Português (BR)](https://vidleaf.app/pt-BR/guides/youtube-bilingual-notes)
- **Douyin, RedNote & Chinese Platform Extractors**: [Douyin Video Transcript (EN)](https://vidleaf.app/en/douyin-transcript) · [Xiaohongshu / RedNote Transcript (EN)](https://vidleaf.app/en/xiaohongshu-transcript) · [YouTube 视频总结](https://vidleaf.app/zh/youtube-summary) · [音频转文字](https://vidleaf.app/zh/audio-to-text) · [B站字幕提取](https://vidleaf.app/zh/bilibili-transcript) · [播客转文字总入口](https://vidleaf.app/zh/podcast-transcript) · [喜马拉雅转文字](https://vidleaf.app/zh/ximalaya-transcript) · [小宇宙播客转文字](https://vidleaf.app/zh/xiaoyuzhou-transcript) · [Apple Podcasts 转文字](https://vidleaf.app/zh/apple-podcasts-transcript) · [西瓜视频与头条转文字](https://vidleaf.app/zh/xigua-video-transcript) · [央视网视频转文字](https://vidleaf.app/zh/cctv-video-transcript) · [抖音视频转文字](https://vidleaf.app/zh/douyin-transcript) · [小红书视频转文字](https://vidleaf.app/zh/xiaohongshu-transcript) · [TikTok 视频转文字](https://vidleaf.app/zh/tiktok-video-transcript) · [Vimeo 字幕提取](https://vidleaf.app/zh/vimeo-video-transcript) · [Facebook 视频转文字](https://vidleaf.app/zh/facebook-video-transcript) · [X 视频字幕提取](https://vidleaf.app/zh/x-video-transcript)
- **1-on-1 Tool Comparisons**: [BibiGPT Alternative](https://vidleaf.app/en/alternatives/bibigpt) · [TurboScribe Alternative](https://vidleaf.app/en/alternatives/turboscribe) · [Notta Alternative](https://vidleaf.app/en/alternatives/notta) · [DownSub Alternative](https://vidleaf.app/en/alternatives/downsub) · [NoteGPT Alternative](https://vidleaf.app/en/alternatives/notegpt) · [Tactiq Alternative](https://vidleaf.app/en/alternatives/tactiq) · [Filmot Alternative](https://vidleaf.app/en/alternatives/filmot) · [通义听悟替代](https://vidleaf.app/zh/alternatives/tingwu)（[繁體中文](https://vidleaf.app/zh-Hant/alternatives/tingwu)）· [飞书妙记替代](https://vidleaf.app/zh/alternatives/feishu-minutes)（[繁體中文](https://vidleaf.app/zh-Hant/alternatives/feishu-minutes)）
- **Research Guides & CC BY Archive**: [Bilibili SRT Subtitle Guide](https://vidleaf.app/en/guides/bilibili-srt) · [Search Bilibili Transcripts](https://vidleaf.app/en/guides/search-bilibili-transcript) · [Transcripts Without Captions](https://vidleaf.app/en/guides/youtube-transcript-without-captions) · [Podcast Speaker Labels](https://vidleaf.app/en/guides/youtube-podcast-transcription) · [Search Exact Quotes](https://vidleaf.app/en/guides/search-youtube-transcript)（[中文指南](https://vidleaf.app/zh/guides/search-youtube-transcript)）· [B站多P课程批量提取字幕](https://vidleaf.app/zh/guides/bilibili-multi-part-course)（[繁體中文](https://vidleaf.app/zh-Hant/guides/bilibili-multi-part-course)）· [B站无字幕视频转文字](https://vidleaf.app/zh/guides/bilibili-transcript-without-captions)（[繁體中文](https://vidleaf.app/zh-Hant/guides/bilibili-transcript-without-captions)）· [考研考公网课转文字笔记](https://vidleaf.app/zh/guides/kaoyan-course-transcript)（[繁體中文](https://vidleaf.app/zh-Hant/guides/kaoyan-course-transcript)）· [Public CC BY Lecture Archive (100 Full Lectures, 6 Languages)](https://vidleaf.app/en/transcripts/) ([Español](https://vidleaf.app/es/transcripts/) · [中文文库](https://vidleaf.app/zh/transcripts/))
- **Official Browser Extension & Companion Scripts**: [Vidleaf Video Reader on Chrome Web Store](https://chromewebstore.google.com/detail/vidleaf-video-reader/hodadogncffpjilbkdaghpaoafmklfdc) (minimal-permission official Chrome extension) · [blackmirror69/vidleaf-open](https://github.com/blackmirror69/vidleaf-open) (`v1.8.0` — Bookmarklet with 14-platform share/deep-link unwrapping, `vidleaf.app`/`getvidleaf.com` self-link unwrap & paste repair, Tampermonkey Userscript & Obsidian Citation Templates)

## License

Released under the [MIT License](LICENSE).
