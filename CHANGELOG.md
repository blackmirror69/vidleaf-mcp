# Changelog

All notable changes to `vidleaf-mcp` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.5.0] - 2026-12-25

### Added
- **RedNote `r.rednote.com/o/` Short Links, Feishu Redirector Unwrapping, X `/mediaViewer` & TikTok Promo Filtering (`src/vidleaf_mcp/urls.py` & `js/core.mjs`)**:
  - Recognizes Xiaohongshu / RedNote international mobile short links (`r.rednote.com/o/<1-64 alphanumeric>`, including schemeless bare URLs) as platform `"xiaohongshu"`, normalizes pasted host typos `www.r.rednote.com/o/<id>` and `www.rednote.com/o/<id>` to `https://r.rednote.com/o/<id>`, and excludes `r.rednote.com` from `podcastrss` fallback domains.
  - Unwraps single-hop Feishu safety interstitial links (`security.feishu.cn/link/safety?target=...`), including bare/schemeless paste forms.
  - Normalizes X (Twitter) fullscreen status URLs (`/<user-or-i>/status(es)/<id>/mediaViewer` and `/i/web/status/<id>/mediaViewer`) to clean status URLs without `/mediaViewer` while rejecting non-video `/photo/...` and `/i/broadcasts|spaces|events/...` paths.
  - Exported `is_tiktok_app_promo_url` (Python) and `isTiktokAppPromoUrl` (Node.js) to filter TikTok / TikTok Lite app-download promo banners (`/tiktoklite`, `/download`) out of mobile share copy so real video links (`vm.tiktok.com/...`, `tiktok.com/@.../video/...`) extract cleanly.
- **Symmetric Dual-Domain `SELF_HOSTS` Self-Link Unwrapping (`vidleaf.app` & `getvidleaf.com`)**:
  - Exported `SELF_HOSTS` across `vidleaf.app` and `getvidleaf.com` (`www.`, `m.`, bare) with strict single-hop `/open?url=<inner>` unwrapping (blocking recursive self-host targets), reader `#/v/<key>` hash unwrapping across all supported platforms, domain-swap path unwrapping (`/watch?v=`, `/shorts|embed|live|v|e/`, `/video/`, `/bangumi/play/`, `/cheese/play/`, `/<user>/status/`), and public CC BY lecture transcript path unwrapping (`/<locale>/transcripts/<slug>-<11-char YT ID>`).
  - Documented optional `VIDLEAF_BASE_URL=https://getvidleaf.com` fallback configuration for networks where `.app` domains resolve slowly.

### Fixed
- **Strict `BV1[0-9A-Za-z]{9}` Enforcement**: Tightened Bilibili bare `BV` token and `bilibili://video/` deep-link patterns from `BV[0-9A-Za-z]{10}` to `BV1[0-9A-Za-z]{9}` in both Python and Node.js so non-`BV1` 12-character alphanumeric tokens are never misclassified as Bilibili video IDs.
- **Expanded Multilingual Guide & Entity Documentation**: Synced 6-locale YouTube Transcript Tools Comparison guides, YouTube Transcript to Markdown Research Notes guides, Bilingual Notes guides, Audio-to-Text & Chinese YouTube Summary tools, and About Vidleaf entity pages alongside companion `vidleaf-open` `v1.7.0`.

## [1.4.0] - 2026-12-20

### Added
- **Official Douyin, Ximalaya & Filmot Share Alias Normalization (`src/vidleaf_mcp/urls.py` & `js/core.mjs`)**:
  - Canonicalizes official Douyin Jingxuan mobile video shares (`jingxuan.douyin.com/m/video/<10-25 digits>`) and Douyin Xigua shares (`iesdouyin.com/xg/video/<10-25 digits>`, `www.iesdouyin.com/xg/video/...`) directly to `https://www.douyin.com/video/<id>`, including schemeless `jingxuan.douyin.com` bare-host extraction.
  - Resolves Ximalaya Gatekeeper podcast share track links (`ximalaya.com/gatekeeper/podcast-share/sound/<id>` across `www.`, `m.`, `mobile.`, bare, and `jt=` internal wrappers) to canonical `https://www.ximalaya.com/sound/<id>`, while rejecting `/gatekeeper/podcast-share/album/<id>` directory links as non-track paths.
  - Unwraps Filmot video and side-by-side wrapper links (`filmot.com/video/<11-char YT ID>`, `filmot.com/sidebyside/<11-char YT ID>`) and bare YouTube root ID links (`youtube.com/<11-char ID>` containing at least one `[A-Z0-9_-]` and no `?v=`) to canonical `https://www.youtube.com/watch?v=<id>`, while excluding `filmot.com` from `podcastrss` fallback domains.
  - Exported `normalize_video_url` (Python) and `normalizeVideoUrl` (Node.js) alongside `extract_video_url` / `extractVideoUrl` with 100% dual-runtime parity.
- **Damaged Scheme, Hostname Whitespace & Glued Double-Paste Repair**:
  - Repairs clipped leading schemes (`ttps://`, `tps://`, `://` -> `https://`; `ttp://` -> `http://`) when the repaired target is a valid supported video, podcast, or RSS URL.
  - Repairs accidental horizontal spaces inside explicit or bare known video/podcast hostnames (e.g. `w w w.youtube.com/...`, `https://www. bilibili.com/...`, `m. youtube.com/...`, `v. douyin.com/...`, `podcasts. apple.com/...`, `music. youtube.com/...`).
  - Splits glued double-pasted URLs without whitespace (`url1https://url2`) so the first valid URL extracts and normalizes cleanly.
- **GitHub Actions Node 24 Runtime & 6-Locale Documentation Sync**:
  - Upgraded GitHub Actions workflows (`ci.yml`, `publish.yml`, `publish-mcp-registry.yml`) to Node 24 action major releases (`actions/checkout@v7`, `actions/setup-node@v7`, `actions/setup-python@v7`, `actions/upload-artifact@v7`, `actions/download-artifact@v8`) while preserving OIDC PyPI, npm SLSA Provenance, and MCP Registry CDN indexing checks.
  - Synced 29 newly launched 6-locale Podcast Transcript Hub, Ximalaya Transcript, CCTV Video Transcript, Search Bilibili Transcript guide, and Traditional Chinese course/comparison links alongside companion `vidleaf-open` `v1.6.0`.

## [1.3.0] - 2026-12-13

### Added
- **14-Platform Video & Podcast URL Parity (`src/vidleaf_mcp/urls.py` & `js/core.mjs`)**: Expanded URL extraction, normalization, schemeless bare-host detection, and `detect_platform` / `detectPlatform` across 6 new podcast and video platforms alongside the existing 8 (`youtube`, `bilibili`, `tiktok`, `vimeo`, `facebook`, `douyin`, `xiaohongshu`, `x`):
  - `xiaoyuzhou`: `xiaoyuzhoufm.com` (`www.`, `m.`, bare) `/episode/<24hex>`.
  - `ximalaya`: `ximalaya.com` (`www.`, `m.`, `mobile.`) single tracks, `/<category>/<album>/<track>`, `/jt/` internal sound links, and `xima.tv` short links (routing `ximalaya.com/album/<id>.xml` to `podcastrss`).
  - `applepodcasts`: `podcasts.apple.com` and `itunes.apple.com` show and `?i=<episode>` URLs, preserving UTF-8/CJK show slugs inside `/podcast/<slug>/id<digits>` while trimming glued CJK share text after the query value.
  - `podcastrss`: Public Podcast RSS feeds and `#vidleaf_ep=<16hex>` episodes (`feeds.*`, `rss.*`, `feed.*`, `.rss`/`.xml`, `/feed/podcast`, `/podcast/rss`, `/podcast/feed`, `/episodes/feed`, `anchor.fm`, `api.substack.com`, `omnycontent.com`, `audioboom.com`, `pinecast.com`, `spreaker.com`, `podcasts.files.bbci.co.uk`, `ximalaya.com/album/<id>.xml`), excluding sitemaps/manifests, localhost/IPs, and cloud-drive hosts.
  - `toutiao`: `toutiao.com/video/<10-25 digits>`, `m.toutiao.com/is/<token>`, `ixigua.com/(?:video/)?<10-25 digits>`, and `v.ixigua.com/<token>`.
  - `cctv`: `*.cctv.com` and `*.cntv.cn` VOD URLs (`VIDE`, `ARTI`, `/video/.../<32hex>`, `?guid=<32hex>`, `?pid=<32hex>`).
- **App deep links, single-hop redirectors & domain-swap shortcuts**:
  - Added `bilibili://bangumi/season/ep<id>` (`https://www.bilibili.com/bangumi/play/ep<id>`) and `biliintl://video/<id>` (`https://www.bilibili.tv/en/video/<id>`) deep-link resolution.
  - Added strict single-hop interstitial redirector unwrapping (`link.zhihu.com`, `link.juejin.cn`, `link.csdn.net`, `link.wtturl.cn`, `link.jianshu.com`, `c.pc.qq.com`, `weixin110.qq.com`, `weibo.cn/sinaurl`, `google.com/url`, `youtube.com/redirect`, `l.facebook.com`, `lm.facebook.com`, `out.reddit.com`, `t.umblr.com`, `ref.gamer.com.tw`).
  - Preserved non-ASCII CJK search paths in `douyin.com/<path>?...modal_id=<10-25 digits>` while trimming glued CJK share text after the query string, and expanded `domain_swap_url` to Douyin `/video/<18-25 digits>` and Facebook `/watch?v=<10-20 digits>`.
- **Official npm short package (`npx -y vidleaf-mcp`) & MCP Registry 3-package manifest**: Added `npm` (`vidleaf-mcp`, `runtimeHint: "npx"`) alongside `pypi` (`uvx`) and `mcpb` in `server.json`, updated `.github/workflows/publish.yml` for ESM-safe version reading and sequenced MCP Registry publishing after both PyPI and npm, and synced TDQS tool schemas (`src/vidleaf_mcp/tools.py` & `js/tools.json`) for Podcasting 2.0 `<podcast:transcript>` and 14-platform support.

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
