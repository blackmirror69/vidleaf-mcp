# Vidleaf MCP Server 与命令行工具（`vidleaf-mcp`）

[![PyPI](https://img.shields.io/pypi/v/vidleaf-mcp?color=0f766e)](https://pypi.org/project/vidleaf-mcp/)
[![Glama Score](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp/badges/score.svg)](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Vidleaf](https://img.shields.io/badge/在线阅读工作台-vidleaf.app-0f766e)](https://vidleaf.app/)

**[English](README.md)** · **[简体中文](README.zh-CN.md)** · **[更新日志](CHANGELOG.md)**

面向 **Claude Desktop、Cursor、Cherry Studio、Windsurf、Cline、Claude Code 与终端工作流** 的零依赖开源 **MCP Server 与 CLI 工具**：直接读取 **B站（含多 P 课程、番剧、`b23.tv`）、YouTube、抖音、小红书、TikTok、Vimeo、Facebook（视频与 Reels）及 X（Twitter）** 等 **8 大平台**视频的带时间戳字幕逐字稿、检索关键原话，或一键生成 `https://vidleaf.app/open?url=...` 深度阅读与章节总结链接。

大模型客户端原生往往无法读取 B 站字幕、无法剥离抖音/小红书/TikTok 整段分享口令，遇到无字幕硬字幕视频时也缺少安全转写兜底。`vidleaf-mcp` 无需配置任何 API Key 即可免费读取平台现有字幕，并在真无字幕视频上返回直达 **[Vidleaf 工作台](https://vidleaf.app/)** 的确认链接（不静默触发语音计费）。

---

## 核心特性

- **8 大视频平台统一接入**：支持 [B站字幕提取](https://vidleaf.app/zh/bilibili-transcript)（含中文粘连 `BV` 号、`bilibili://` 客户端深链分享、`b23.tv`、`?p=` 分 P、番剧与课堂）、[YouTube 字幕提取](https://vidleaf.app/zh/youtube-transcript)（含 [YouTube Shorts](https://vidleaf.app/zh/youtube-shorts-transcript)）、[抖音视频转文字](https://vidleaf.app/zh/douyin-transcript)（支持直接粘贴整段分享口令）、[小红书视频转文字](https://vidleaf.app/zh/xiaohongshu-transcript)（`xhslink.com` / `rednote.com`）、[TikTok 视频转文字](https://vidleaf.app/zh/tiktok-video-transcript)（`vm.tiktok.com` / `vt.tiktok.com`）、[Vimeo 字幕提取](https://vidleaf.app/zh/vimeo-video-transcript)（`vimeo.com` / `player.vimeo.com`）、[Facebook 视频/Reels](https://vidleaf.app/zh/facebook-video-transcript) 与 [X 视频推文](https://vidleaf.app/zh/x-video-transcript)，并自动补全省略 `https://` 的无协议裸域名链接。
- **免 Key 免登录读现成字幕**：已有官方或自动字幕直接返回 `[MM:SS]` 结构化文本（支持 `timestamped`、`markdown`、`srt`、`plain`）。
- **无字幕视频安全兜底（`asr_confirmation_required`）**：遇到无现成字幕的视频（如抖音/小红书硬字幕短视频或无轨录播），绝不后台静默扣费，而是返回视频标题、时长与直达 `https://vidleaf.app/open?url=...` 的一键打开链接，方便在浏览器核对免费额度后执行[无字幕语音转写](https://vidleaf.app/zh/guides/youtube-transcript-without-captions)或[播客多人说话人识别](https://vidleaf.app/zh/guides/youtube-podcast-transcription)。
- **Python 与 Node.js 双生态零第三方依赖**：纯标准库实现，秒级启动，支持 `npx`、`uvx`、Claude Desktop `.mcpb` 一键扩展包与 Docker。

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

### 方式二：`npx`（Node.js 生态，免预装直连）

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

- **Claude Code 一行命令添加**：`claude mcp add vidleaf -- uvx vidleaf-mcp`（或 Node：`claude mcp add vidleaf -- npx -y github:blackmirror69/vidleaf-mcp`）
- **Cherry Studio 配置**：设置 → MCP 服务器 → 添加服务器 → 类型选 `STDIO`，命令填 `uvx`，参数填 `vidleaf-mcp`（或命令填 `npx`，参数填 `-y github:blackmirror69/vidleaf-mcp`）。

---

## 提供的 3 个 MCP 工具

1. **`read_video_transcript`**：读取指定视频的带时间戳字幕分页、可用语言轨列表，并附带 `open_url`（边看边读）与 `summary_open_url`（章节总结）。
2. **`search_video_transcript`**：在不把两小时长视频全部塞进上下文的前提下，跨句检索 1–10 个关键词或原话短语，返回精确 `[MM:SS]` 时间戳与前后文。
3. **`build_vidleaf_open_link`**：纯本地离线剥离抖音/小红书/TikTok/B站手机分享文案，生成 8 大平台标准化的 `https://vidleaf.app/open?url=...`、域名替换短链与 Obsidian/Markdown 引用块。

---

## 命令行（CLI）用法

```bash
# 读取 B 站、YouTube、Vimeo 或 TikTok 视频的 Markdown 带时间戳逐字稿
vidleaf-mcp read "BV1GJ411x7h7" --lang zh --format markdown

# 在长视频字幕中精确检索原话与时间戳
vidleaf-mcp search "https://www.youtube.com/watch?v=UF8uR6Z6KLc" "connect the dots"

# 从抖音/小红书/TikTok 分享口令离线提取直达 Vidleaf 章节总结页的链接
vidleaf-mcp open "7.43 复制打开抖音看看 https://v.douyin.com/iYxxxxxx/" --goal summary --locale zh
```

---

## 在线调试与质量评分（Glama MCP）

安装前可通过 **[Glama MCP 目录页（已获 A 级评分）](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)** 在线查看工具 Schema 质量评分（TDQS），或使用 [Glama MCP Inspector](https://glama.ai/mcp/inspector) 在浏览器内直接测试工具调用。

---

## 相关链接与配套工具

- **Vidleaf 6 语工作台**：[简体中文](https://vidleaf.app/) · [English](https://vidleaf.app/en/) · [Español](https://vidleaf.app/es/) · [日本語](https://vidleaf.app/ja/) · [Português (BR)](https://vidleaf.app/pt-BR/) · [繁體中文](https://vidleaf.app/zh-Hant/)
- **平台与本地音视频工具专页**：[YouTube 字幕提取](https://vidleaf.app/zh/youtube-transcript) · [YouTube Shorts 字幕提取](https://vidleaf.app/zh/youtube-shorts-transcript) · [B站字幕提取](https://vidleaf.app/zh/bilibili-transcript) · [B站视频总结](https://vidleaf.app/zh/bilibili-summary) · [抖音视频转文字](https://vidleaf.app/zh/douyin-transcript)（[Douyin EN](https://vidleaf.app/en/douyin-transcript)）· [小红书视频转文字](https://vidleaf.app/zh/xiaohongshu-transcript)（[RedNote EN](https://vidleaf.app/en/xiaohongshu-transcript)）· [TikTok 视频转文字](https://vidleaf.app/zh/tiktok-video-transcript) · [Vimeo 字幕提取](https://vidleaf.app/zh/vimeo-video-transcript) · [Facebook 视频转文字](https://vidleaf.app/zh/facebook-video-transcript) · [X 视频字幕提取](https://vidleaf.app/zh/x-video-transcript) · [视频字幕翻译](https://vidleaf.app/zh/video-subtitle-translator) · [MP4 视频转文字](https://vidleaf.app/zh/mp4-to-text) · [会议录音转纪要](https://vidleaf.app/zh/meeting-recording-transcript) · [本地 SRT/VTT 格式转换](https://vidleaf.app/zh/srt-converter)
- **实用指南与 1v1 竞品对比（全 6 语覆盖）**：[B站 SRT 字幕下载指南](https://vidleaf.app/zh/guides/bilibili-srt)（[English Guide](https://vidleaf.app/en/guides/bilibili-srt)）· [DownSub 对比](https://vidleaf.app/zh/alternatives/downsub) · [NoteGPT 对比](https://vidleaf.app/zh/alternatives/notegpt) · [Tactiq 对比](https://vidleaf.app/zh/alternatives/tactiq) · [Filmot 对比](https://vidleaf.app/zh/alternatives/filmot)（均提供全 6 语版本）
- **公开课逐字稿文库（100 篇全 6 语）**：[中文公开课逐字稿文库](https://vidleaf.app/zh/transcripts/) · [English CC BY Archive](https://vidleaf.app/en/transcripts/) · [Archivo en Español](https://vidleaf.app/es/transcripts/)
- **浏览器书签脚本与 Obsidian 模板（`v1.4.0`）**：[blackmirror69/vidleaf-open](https://github.com/blackmirror69/vidleaf-open)（覆盖 8 大平台并支持分享口令、`bilibili://` 深链与无协议链接清洗的单行书签脚本、Tampermonkey 油猴脚本与引文模板）

## 开源许可

本项目基于 [MIT License](LICENSE) 开源发布。
