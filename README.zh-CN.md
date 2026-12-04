# Vidleaf MCP Server 与命令行工具（`vidleaf-mcp`）

[![Glama Score](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp/badges/score.svg)](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Vidleaf](https://img.shields.io/badge/在线阅读工作台-vidleaf.app-0f766e)](https://vidleaf.app/)

**[English](README.md)** · **[简体中文](README.zh-CN.md)**

面向 **Claude Desktop、Cursor、Cherry Studio、Windsurf、Cline、Claude Code 与终端工作流** 的零依赖开源 **MCP Server 与 CLI 工具**：直接读取 **B站（含多 P 课程、番剧、`b23.tv`）、YouTube、抖音、小红书、Facebook（视频与 Reels）及 X（Twitter）** 视频的带时间戳字幕逐字稿、检索关键原话，或一键生成 `https://vidleaf.app/open?url=...` 深度阅读与章节总结链接。

大模型客户端原生往往无法读取 B 站字幕、无法剥离抖音/小红书整段分享口令，遇到无字幕硬字幕视频时也缺少安全转写兜底。`vidleaf-mcp` 无需配置任何 API Key 即可免费读取平台现有字幕，并在真无字幕视频上返回直达 **[Vidleaf 工作台](https://vidleaf.app/)** 的确认链接（不静默触发语音计费）。

---

## 核心特性

- **6 大视频平台统一接入**：支持 [B站字幕提取](https://vidleaf.app/zh/bilibili-transcript)（BV 号、`b23.tv`、`?p=` 分 P、番剧与课堂）、[YouTube 字幕提取](https://vidleaf.app/zh/youtube-transcript)、[抖音视频转文字](https://vidleaf.app/zh/douyin-transcript)（支持直接粘贴整段分享口令）、[小红书视频转文字](https://vidleaf.app/zh/xiaohongshu-transcript)（`xhslink.com` 分享文本）、Facebook 视频/Reels 与 X 视频推文。
- **免 Key 免登录读现成字幕**：已有官方或自动字幕直接返回 `[MM:SS]` 结构化文本（支持 `timestamped`、`markdown`、`srt`、`plain`）。
- **无字幕视频安全兜底（`asr_confirmation_required`）**：遇到无现成字幕的视频（如抖音/小红书硬字幕短视频或无轨录播），绝不后台静默扣费，而是返回视频标题、时长与直达 `https://vidleaf.app/open?url=...` 的一键打开链接，方便在浏览器核对免费额度后执行[无字幕语音转写](https://vidleaf.app/zh/guides/youtube-transcript-without-captions)或[播客多人说话人识别](https://vidleaf.app/zh/guides/youtube-podcast-transcription)。
- **Python 与 Node.js 双生态零第三方依赖**：纯标准库实现，秒级启动，支持 `uvx`、`pipx`、`npx` 与 Docker。

---

## 一键接入配置（Claude / Cursor / Cherry Studio）

### 方式一：`npx`（Node.js 生态，免预装直连）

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

### 方式二：`uvx`（Python 生态，免预装直连）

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

### 方式三：Docker / OCI 容器（官方 MCP Registry 镜像）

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

- **Claude Code 一行命令添加**：`claude mcp add vidleaf -- npx -y github:blackmirror69/vidleaf-mcp`
- **Cherry Studio 配置**：设置 → MCP 服务器 → 添加服务器 → 类型选 `STDIO`，命令填 `npx`，参数填 `-y github:blackmirror69/vidleaf-mcp`。

---

## 提供的 3 个 MCP 工具

1. **`read_video_transcript`**：读取指定视频的带时间戳字幕分页、可用语言轨列表，并附带 `open_url`（边看边读）与 `summary_open_url`（章节总结）。
2. **`search_video_transcript`**：在不把两小时长视频全部塞进上下文的前提下，跨句检索 1–10 个关键词或原话短语，返回精确 `[MM:SS]` 时间戳与前后文。
3. **`build_vidleaf_open_link`**：纯本地离线剥离抖音/小红书/B站手机分享文案，生成标准化的 `https://vidleaf.app/open?url=...`、域名替换短链与 Obsidian/Markdown 引用块。

---

## 命令行（CLI）用法

```bash
# 读取 B 站或 YouTube 视频的 Markdown 带时间戳逐字稿
vidleaf-mcp read "BV1GJ411x7h7" --lang zh --format markdown

# 在长视频字幕中精确检索原话与时间戳
vidleaf-mcp search "https://www.youtube.com/watch?v=UF8uR6Z6KLc" "connect the dots"

# 从抖音/小红书分享口令离线提取直达 Vidleaf 章节总结页的链接
vidleaf-mcp open "7.43 复制打开抖音看看 https://v.douyin.com/iYxxxxxx/" --goal summary --locale zh
```

---

## 在线调试与质量评分（Glama MCP）

安装前可通过 **[Glama MCP 目录页](https://glama.ai/mcp/servers/blackmirror69/vidleaf-mcp)** 在线查看工具 Schema 质量评分（TDQS），或使用 [Glama MCP Inspector](https://glama.ai/mcp/inspector) 在浏览器内直接在线测试工具调用。

---

## 相关链接与配套工具

- **Vidleaf 多语言工作台**：[简体中文](https://vidleaf.app/) · [English](https://vidleaf.app/en/) · [Español](https://vidleaf.app/es/) · [日本語](https://vidleaf.app/ja/) · [Português (BR)](https://vidleaf.app/pt-BR/) · [繁體中文](https://vidleaf.app/zh-Hant/)
- **公开课 CC BY 逐字稿文库**：[中文文库](https://vidleaf.app/zh/transcripts/) · [English Archive](https://vidleaf.app/en/transcripts/)
- **浏览器书签脚本与 Obsidian 模板**：[blackmirror69/vidleaf-open](https://github.com/blackmirror69/vidleaf-open)

## 开源许可

本项目基于 [MIT License](LICENSE) 开源发布。
