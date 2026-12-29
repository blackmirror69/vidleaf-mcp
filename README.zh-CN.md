# Vidleaf MCP Server 与命令行工具（`vidleaf-mcp`）

[![PyPI](https://img.shields.io/pypi/v/vidleaf-mcp?color=0f766e)](https://pypi.org/project/vidleaf-mcp/)
[![npm](https://img.shields.io/npm/v/vidleaf-mcp?color=0f766e)](https://www.npmjs.com/package/vidleaf-mcp)
[![Glama Score](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp/badges/score.svg)](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Vidleaf](https://img.shields.io/badge/在线阅读工作台-vidleaf.app-0f766e)](https://vidleaf.app/)

**[English](README.md)** · **[简体中文](README.zh-CN.md)** · **[更新日志](CHANGELOG.md)**

面向 **Claude Desktop、Cursor、Cherry Studio、Windsurf、Cline、Claude Code 与终端工作流** 的零依赖开源 **MCP Server 与 CLI 工具**：直接读取 **B站（含多 P 课程、番剧、`b23.tv`、`bilibili://` 与 `biliintl://`）、YouTube、小宇宙、喜马拉雅、Apple Podcasts、公开播客 RSS、今日头条/西瓜视频、央视网（CCTV/CNTV）、抖音、小红书、TikTok、Vimeo、Facebook（视频与 Reels）及 X（Twitter）** 等 **14 大音视频与播客平台**的带时间戳逐字稿、检索关键原话，或一键生成 `https://vidleaf.app/open?url=...` 深度阅读与章节总结链接。

大模型客户端原生往往无法读取 B 站多 P 字幕、无法解析 Podcasting 2.0 `<podcast:transcript>` 播客字幕轨、无法剥离抖音/小红书/小宇宙/Apple Podcasts 分享口令与飞书/知乎/掘金/微博外链中转页，遇到无字幕音视频时也缺少安全转写兜底。`vidleaf-mcp` 无需配置任何 API Key 即可免费读取平台现有字幕与 Podcasting 2.0 播客文稿，并在无字幕播客或视频上返回直达 **[Vidleaf 工作台](https://vidleaf.app/)** 的确认链接（不静默触发语音计费）。

---

## 核心特性

- **14 大视频与播客平台统一接入**：支持 [B站字幕提取](https://vidleaf.app/zh/bilibili-transcript)（含严格 `BV1` 前缀校验与中文/`BV1...https://...` 粘连拆分、`bilibili://video/`、`bilibili://bangumi/season/ep...`、`biliintl://video/`、`b23.tv`、`?p=` 分 P、番剧与课堂、`downsub.com`/`savesubs.com`/`bilibilivideosdownloader.com` 包装链接解包及 `t.bilibili.com`/`/opus/` 图文动态过滤）、[YouTube 字幕提取](https://vidleaf.app/zh/youtube-transcript)（含 [YouTube Shorts](https://vidleaf.app/zh/youtube-shorts-transcript)、`youtube.com/<视频ID>` 裸路径与 `filmot.com` 包装链接）、[小宇宙播客转文字](https://vidleaf.app/zh/xiaoyuzhou-transcript)（`xiaoyuzhoufm.com/episode/`）、[喜马拉雅转文字](https://vidleaf.app/zh/ximalaya-transcript)（单条声音、`/m-revision/` 与 `/mobile-playpage/track/` 移动分享页、`/gatekeeper/podcast-share/sound/` 与 `xima.tv` 短链）、[Apple Podcasts 转文字](https://vidleaf.app/zh/apple-podcasts-transcript)（完整保留中文节目名路径并自动剥离尾部粘连分享文案）、[公开播客 RSS 转文字](https://vidleaf.app/zh/podcast-transcript)（`feeds.*`、`rss.*`、`.rss`/`.xml`、`anchor.fm`、`api.substack.com`、`ximalaya.com/album/<id>.xml` 及 `#vidleaf_ep=`）、[西瓜视频与今日头条转文字](https://vidleaf.app/zh/xigua-video-transcript)（`toutiao.com/video/`、`m.toutiao.com/is/`、`ixigua.com`、`v.ixigua.com`）、[央视网 CCTV / CNTV 视频转文字](https://vidleaf.app/zh/cctv-video-transcript)（`*.cctv.com`、`*.cctv.cn`、`*.cntv.cn` 的 `VIDE`、`ARTI`、`?guid=`）、[抖音视频转文字](https://vidleaf.app/zh/douyin-transcript)（含 `jingxuan.douyin.com/m/video/`、`iesdouyin.com/xg/video/`、中文搜索路径 `modal_id` 与分享口令）、[小红书视频转文字](https://vidleaf.app/zh/xiaohongshu-transcript)（含多语言前缀路径 `/<locale>/explore|discovery/item/...`、`r.rednote.com/o/` 国际版短链及 `www.` 域名拼写自动纠错）、[TikTok 视频转文字](https://vidleaf.app/zh/tiktok-video-transcript)（自动跳过分享文案中的 `/tiktoklite` 与 `/download` 下载推广链接）、[Vimeo 字幕提取](https://vidleaf.app/zh/vimeo-video-transcript)、[Facebook 视频/Reels](https://vidleaf.app/zh/facebook-video-transcript) 与 [X 视频推文](https://vidleaf.app/zh/x-video-transcript)（含 `/status/<id>/mediaViewer` 全屏播放链接规范化），并支持飞书（`security.feishu.cn/link/safety`）/知乎/掘金/CSDN/微博/Google 等单跳外链中转自动解包、`vidleaf.app` 与 `getvidleaf.com` 自站链接（`/open?url=`、`#/v/...`、域名替换与公开课逐字稿路径）对称解包、短链尾部 `%C2%A0`/`%E3%80%80` 编码空白口令剥离、残缺协议头（`ttps://`/`://`）修复、域名内部误插空格修复、双链接无空格粘连拆分及无协议裸域名补全。
- **免 Key 免登录直读现成字幕与 Podcasting 2.0 播客文稿**：已有官方字幕、自动字幕或播客 RSS 内置 `<podcast:transcript>` 免费直读，直接返回 `[MM:SS]` 结构化文本（支持 `timestamped`、`markdown`、`srt`、`plain`）。
- **无字幕播客/视频安全兜底（`asr_confirmation_required`）**：遇到无现成字幕的播客单集或硬字幕短视频，绝不后台静默扣费，而是返回标题、时长与直达 `https://vidleaf.app/open?url=...` 的一键打开链接，方便在浏览器核对免费额度后执行[B站无字幕视频转文字](https://vidleaf.app/zh/guides/bilibili-transcript-without-captions)、[YouTube 无字幕语音转写](https://vidleaf.app/zh/guides/youtube-transcript-without-captions)或[播客多人说话人识别](https://vidleaf.app/zh/guides/youtube-podcast-transcription)。
- **Python（`uvx`）与 Node.js（`npx`）双官方短包名零依赖**：纯标准库实现，秒级启动，同时提供 PyPI `uvx vidleaf-mcp`、npm `npx -y vidleaf-mcp`、Claude Desktop `.mcpb` 一键扩展包与 Docker。

---

## 一键接入配置（Claude / Cursor / Cherry Studio）

### 方式一：`uvx`（PyPI 官方短包名，免预装一行直连）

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

*（亦可直接执行 `pip install vidleaf-mcp` 或 `pipx install vidleaf-mcp`，包主页：[pypi.org/project/vidleaf-mcp](https://pypi.org/project/vidleaf-mcp/)。）*

### 方式二：`npx`（npm 官方短包名，免预装一行直连）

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

*（已发布至 [npmjs.com/package/vidleaf-mcp](https://www.npmjs.com/package/vidleaf-mcp) 并附带 GitHub OIDC 构建溯源签名；亦可通过 `npx -y github:blackmirror69/vidleaf-mcp` 从源码运行。）*

### 方式三：Claude Desktop 一键扩展包（`.mcpb` — 官方 MCP Registry 分发包）

直接下载最新 Release 附件 **[`vidleaf-mcp.mcpb`](https://github.com/blackmirror69/vidleaf-mcp/releases/latest/download/vidleaf-mcp.mcpb)**，双击或拖入 **Claude Desktop → Settings → Extensions** 即可完成零命令行安装。

### 方式四：Docker 本地源码构建（免镜像仓库登录）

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

> **可选环境变量**：如需将 MCP 读取记录同步到个人 Vidleaf 历史，可将 `VIDLEAF_SESSION_COOKIE` 设为你的 `vsub_session` 值（留空即可免费匿名读取）；若所在网络访问 `.app` 域名较慢，可按需设置 `VIDLEAF_BASE_URL=https://getvidleaf.com`。

- **Claude Code 一行命令添加**：`claude mcp add vidleaf -- uvx vidleaf-mcp`（或 Node：`claude mcp add vidleaf -- npx -y vidleaf-mcp`）
- **Cherry Studio 配置**：设置 → MCP 服务器 → 添加服务器 → 类型选 `STDIO`，命令填 `uvx`，参数填 `vidleaf-mcp`（或命令填 `npx`，参数填 `-y vidleaf-mcp`）。

---

## 提供的 3 个 MCP 工具

1. **`read_video_transcript`**：读取 14 大平台视频或 Podcasting 2.0 播客单集的带时间戳字幕分页、可用语言轨列表，并附带 `open_url`（边听边读/确认转写）与 `summary_open_url`（章节总结）。
2. **`search_video_transcript`**：在不把两小时长视频或长播客全部塞进上下文的前提下，跨句检索 1–10 个关键词或原话短语，返回精确 `[MM:SS]` 时间戳、前后文与直达阅读器对应秒数的 `reader_jump_url`。
3. **`build_vidleaf_open_link`**：纯本地离线剥离抖音/小红书/小宇宙/Apple Podcasts/B站手机分享文案、App 深链及飞书/知乎/微博外链中转页（自动保留原链接 `?t=` / `?start=` / `#t=` 时间戳），生成 14 大平台标准化的 `https://vidleaf.app/open?url=...`、域名替换短链与 Obsidian/Markdown 引用块。

---

## 命令行（CLI）用法

```bash
# 读取 B 站、YouTube、播客 RSS、Vimeo 或 TikTok 的 Markdown 带时间戳逐字稿
vidleaf-mcp read "BV1GJ411x7h7" --lang zh --format markdown

# 在长视频或播客字幕中精确检索原话与时间戳
vidleaf-mcp search "https://www.youtube.com/watch?v=UF8uR6Z6KLc" "connect the dots"

# 从小宇宙 / Apple Podcasts / 抖音分享口令离线提取直达 Vidleaf 章节总结页的链接
vidleaf-mcp open "https://www.xiaoyuzhoufm.com/episode/65a1b2c3d4e5f60718293a4b" --goal summary --locale zh
```

---

## 在线调试与质量评分（Glama MCP）

安装前可通过 **[Glama MCP 目录页（已获 A 级评分）](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)** 在线查看工具 Schema 质量评分（TDQS），或使用 [Glama MCP Inspector](https://glama.ai/mcp/inspector) 在浏览器内直接测试工具调用。

---

## 相关链接与配套工具

- **Vidleaf 6 语工作台、项目介绍与规则条款**：[简体中文](https://vidleaf.app/) · [English](https://vidleaf.app/en/) · [Español](https://vidleaf.app/es/) · [日本語](https://vidleaf.app/ja/) · [Português (BR)](https://vidleaf.app/pt-BR/) · [繁體中文](https://vidleaf.app/zh-Hant/) · [关于 Vidleaf](https://vidleaf.app/about)（[About EN](https://vidleaf.app/en/about)）· [隐私政策](https://vidleaf.app/privacy) · [内容与使用规则](https://vidleaf.app/content-rules)
- **视频、播客与本地音视频工具专页**：[YouTube 字幕提取](https://vidleaf.app/zh/youtube-transcript) · [YouTube Shorts 字幕提取](https://vidleaf.app/zh/youtube-shorts-transcript) · [YouTube 视频总结](https://vidleaf.app/zh/youtube-summary)（[YouTube Summary EN](https://vidleaf.app/en/youtube-summary)）· [音频转文字](https://vidleaf.app/zh/audio-to-text)（[Audio to Text EN](https://vidleaf.app/en/transcribe-audio-to-text)）· [B站字幕提取](https://vidleaf.app/zh/bilibili-transcript) · [B站视频总结](https://vidleaf.app/zh/bilibili-summary) · [播客转文字总入口](https://vidleaf.app/zh/podcast-transcript)（[Podcast EN](https://vidleaf.app/en/podcast-transcript)）· [喜马拉雅转文字](https://vidleaf.app/zh/ximalaya-transcript)（[Ximalaya EN](https://vidleaf.app/en/ximalaya-transcript)）· [小宇宙播客转文字](https://vidleaf.app/zh/xiaoyuzhou-transcript)（[Xiaoyuzhou EN](https://vidleaf.app/en/xiaoyuzhou-transcript)）· [Apple Podcasts 转文字](https://vidleaf.app/zh/apple-podcasts-transcript)（[Apple Podcasts EN](https://vidleaf.app/en/apple-podcasts-transcript)）· [西瓜视频与头条视频转文字](https://vidleaf.app/zh/xigua-video-transcript)（[Xigua EN](https://vidleaf.app/en/xigua-video-transcript)）· [央视网视频转文字](https://vidleaf.app/zh/cctv-video-transcript)（[CCTV EN](https://vidleaf.app/en/cctv-video-transcript)）· [抖音视频转文字](https://vidleaf.app/zh/douyin-transcript)（[Douyin EN](https://vidleaf.app/en/douyin-transcript)）· [小红书视频转文字](https://vidleaf.app/zh/xiaohongshu-transcript)（[RedNote EN](https://vidleaf.app/en/xiaohongshu-transcript)）· [TikTok 视频转文字](https://vidleaf.app/zh/tiktok-video-transcript) · [Vimeo 字幕提取](https://vidleaf.app/zh/vimeo-video-transcript) · [Facebook 视频转文字](https://vidleaf.app/zh/facebook-video-transcript) · [X 视频字幕提取](https://vidleaf.app/zh/x-video-transcript) · [视频字幕翻译](https://vidleaf.app/zh/video-subtitle-translator) · [MP4 视频转文字](https://vidleaf.app/zh/mp4-to-text) · [会议录音转纪要](https://vidleaf.app/zh/meeting-recording-transcript) · [本地 SRT/VTT 格式转换](https://vidleaf.app/zh/srt-converter)
- **全 6 语播客、喜马拉雅、央视网与 B 站/YouTube 实战指南矩阵**：
  - **播客转文字（Podcast Transcript）**：[简体中文](https://vidleaf.app/zh/podcast-transcript) · [繁體中文](https://vidleaf.app/zh-Hant/podcast-transcript) · [English](https://vidleaf.app/en/podcast-transcript) · [Español](https://vidleaf.app/es/podcast-transcript) · [日本語](https://vidleaf.app/ja/podcast-transcript) · [Português (BR)](https://vidleaf.app/pt-BR/podcast-transcript)
  - **喜马拉雅转文字（Ximalaya Transcript）**：[简体中文](https://vidleaf.app/zh/ximalaya-transcript) · [繁體中文](https://vidleaf.app/zh-Hant/ximalaya-transcript) · [English](https://vidleaf.app/en/ximalaya-transcript) · [Español](https://vidleaf.app/es/ximalaya-transcript) · [日本語](https://vidleaf.app/ja/ximalaya-transcript) · [Português (BR)](https://vidleaf.app/pt-BR/ximalaya-transcript)
  - **央视网视频转文字（CCTV Video Transcript）**：[简体中文](https://vidleaf.app/zh/cctv-video-transcript) · [繁體中文](https://vidleaf.app/zh-Hant/cctv-video-transcript) · [English](https://vidleaf.app/en/cctv-video-transcript) · [Español](https://vidleaf.app/es/cctv-video-transcript) · [日本語](https://vidleaf.app/ja/cctv-video-transcript) · [Português (BR)](https://vidleaf.app/pt-BR/cctv-video-transcript)
  - **B站视频台词搜索指南（Search Bilibili Transcript）**：[简体中文](https://vidleaf.app/zh/guides/search-bilibili-transcript) · [繁體中文](https://vidleaf.app/zh-Hant/guides/search-bilibili-transcript) · [English](https://vidleaf.app/en/guides/search-bilibili-transcript) · [Español](https://vidleaf.app/es/guides/search-bilibili-transcript) · [日本語](https://vidleaf.app/ja/guides/search-bilibili-transcript) · [Português (BR)](https://vidleaf.app/pt-BR/guides/search-bilibili-transcript)
  - **YouTube 字幕提取工具横向对比（Compare Transcript Tools）**：[简体中文](https://vidleaf.app/zh/guides/youtube-transcript-tools-comparison) · [繁體中文](https://vidleaf.app/zh-Hant/guides/youtube-transcript-tools-comparison) · [English](https://vidleaf.app/en/guides/youtube-transcript-tools-comparison) · [Español](https://vidleaf.app/es/guides/youtube-transcript-tools-comparison) · [日本語](https://vidleaf.app/ja/guides/youtube-transcript-tools-comparison) · [Português (BR)](https://vidleaf.app/pt-BR/guides/youtube-transcript-tools-comparison)
  - **YouTube 逐字稿转 Markdown 研究笔记（Research Notes Guide）**：[简体中文](https://vidleaf.app/zh/guides/youtube-transcript-to-research-notes) · [繁體中文](https://vidleaf.app/zh-Hant/guides/youtube-transcript-to-research-notes) · [English](https://vidleaf.app/en/guides/youtube-transcript-to-research-notes) · [Español](https://vidleaf.app/es/guides/youtube-transcript-to-research-notes) · [日本語](https://vidleaf.app/ja/guides/youtube-transcript-to-research-notes) · [Português (BR)](https://vidleaf.app/pt-BR/guides/youtube-transcript-to-research-notes)
  - **双语字幕与对照学习笔记指南（Bilingual Notes Guide）**：[简体中文](https://vidleaf.app/zh/guides/bilingual-notes) · [繁體中文](https://vidleaf.app/zh-Hant/guides/bilingual-notes) · [English](https://vidleaf.app/en/guides/youtube-bilingual-notes) · [Español](https://vidleaf.app/es/guides/youtube-bilingual-notes) · [日本語](https://vidleaf.app/ja/guides/youtube-bilingual-notes) · [Português (BR)](https://vidleaf.app/pt-BR/guides/youtube-bilingual-notes)
- **高意图实战教程**：[YouTube 视频怎么搜某句话出处](https://vidleaf.app/zh/guides/search-youtube-transcript)（[Search YouTube EN](https://vidleaf.app/en/guides/search-youtube-transcript)）· [B站视频怎么搜某句话出处](https://vidleaf.app/zh/guides/search-bilibili-transcript) · [B站多P课程怎么批量提取字幕](https://vidleaf.app/zh/guides/bilibili-multi-part-course)（[繁體中文](https://vidleaf.app/zh-Hant/guides/bilibili-multi-part-course)）· [B站视频无字幕怎么转文字](https://vidleaf.app/zh/guides/bilibili-transcript-without-captions)（[繁體中文](https://vidleaf.app/zh-Hant/guides/bilibili-transcript-without-captions)）· [考研考公网课怎么转文字笔记](https://vidleaf.app/zh/guides/kaoyan-course-transcript)（[繁體中文](https://vidleaf.app/zh-Hant/guides/kaoyan-course-transcript)）· [B站 SRT 字幕下载指南](https://vidleaf.app/zh/guides/bilibili-srt)（[English Guide](https://vidleaf.app/en/guides/bilibili-srt)）
- **1v1 竞品对比**：[通义听悟替代](https://vidleaf.app/zh/alternatives/tingwu)（[繁體中文](https://vidleaf.app/zh-Hant/alternatives/tingwu)）· [飞书妙记替代](https://vidleaf.app/zh/alternatives/feishu-minutes)（[繁體中文](https://vidleaf.app/zh-Hant/alternatives/feishu-minutes)）· [BibiGPT 对比](https://vidleaf.app/zh/alternatives/bibigpt) · [TurboScribe 对比](https://vidleaf.app/zh/alternatives/turboscribe) · [Notta 对比](https://vidleaf.app/zh/alternatives/notta) · [DownSub 对比](https://vidleaf.app/zh/alternatives/downsub) · [NoteGPT 对比](https://vidleaf.app/zh/alternatives/notegpt) · [Tactiq 对比](https://vidleaf.app/zh/alternatives/tactiq) · [Filmot 对比](https://vidleaf.app/zh/alternatives/filmot)
- **公开课逐字稿文库（100 篇全 6 语）**：[中文公开课逐字稿文库](https://vidleaf.app/zh/transcripts/) · [English CC BY Archive](https://vidleaf.app/en/transcripts/) · [Archivo en Español](https://vidleaf.app/es/transcripts/)
- **官方 Chrome 扩展、浏览器书签脚本与 Obsidian 模板**：[Chrome 应用商店官方扩展（Vidleaf Video Reader，极简权限）](https://chromewebstore.google.com/detail/vidleaf-video-reader/hodadogncffpjilbkdaghpaoafmklfdc) · [blackmirror69/vidleaf-open](https://github.com/blackmirror69/vidleaf-open)（`v1.8.0` — 覆盖 14 大平台分享口令、`bilibili://` 深链、`vidleaf.app`/`getvidleaf.com` 自站链接解包、残损粘贴修复与无协议链接清洗的单行书签脚本、Tampermonkey 油猴脚本与引文模板）

## 开源许可

本项目基于 [MIT License](LICENSE) 开源发布。
