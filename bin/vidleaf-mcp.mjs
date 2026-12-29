#!/usr/bin/env node
import { createInterface } from "node:readline";
import { parseArgs } from "node:util";
import { SUPPORTED_PLATFORMS, VERSION, VidleafClient, buildOpenUrl } from "../js/core.mjs";
import { PROMPTS, RESOURCES, TOOLS } from "../js/tools.mjs";

const SUPPORTED_PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"];

export class McpStdioServer {
  constructor(client = new VidleafClient()) {
    this.client = client;
    this.negotiatedProtocol = "2025-06-18";
  }

  async handleMessage(msg) {
    const { method, id, params = {} } = msg || {};
    if (id === undefined || id === null) return null;
    try {
      if (method === "initialize") {
        const reqVer = String(params.protocolVersion || "2025-06-18");
        this.negotiatedProtocol = SUPPORTED_PROTOCOLS.includes(reqVer) ? reqVer : SUPPORTED_PROTOCOLS[0];
        return {
          jsonrpc: "2.0",
          id,
          result: {
            protocolVersion: this.negotiatedProtocol,
            capabilities: {
              tools: { listChanged: false },
              prompts: { listChanged: false },
              resources: { subscribe: false, listChanged: false },
            },
            serverInfo: { name: "vidleaf-mcp", version: VERSION },
            instructions:
              "Use Vidleaf tools to fetch timestamped transcripts (including free Podcasting 2.0 <podcast:transcript> tracks), search exact quotes, or build https://vidleaf.app/open?url=... deep-reading and confirmation-gated speech transcription handoff links across 14 platforms: YouTube, Bilibili, TikTok, Vimeo, Facebook, Douyin, Xiaohongshu, X (Twitter), Xiaoyuzhou, Ximalaya, Apple Podcasts, public Podcast RSS, Toutiao/Xigua, and CCTV.",
          },
        };
      }
      if (method === "ping") return { jsonrpc: "2.0", id, result: {} };
      if (method === "tools/list") return { jsonrpc: "2.0", id, result: { tools: TOOLS } };
      if (method === "tools/call") return { jsonrpc: "2.0", id, result: await this.callTool(params.name, params.arguments || {}) };
      if (method === "prompts/list") return { jsonrpc: "2.0", id, result: { prompts: PROMPTS } };
      if (method === "prompts/get") {
        if (params.name !== "summarize-video-with-citations") throw new Error(`Unknown prompt: ${params.name}`);
        const url = params.arguments?.url || "<VIDEO_URL>";
        return {
          jsonrpc: "2.0",
          id,
          result: {
            description: "Summarize video transcript with timestamp citations and Vidleaf deep-reader link.",
            messages: [{ role: "user", content: { type: "text", text: `Call \`read_video_transcript\` on ${url}. Summarize the core chapters and arguments with exact \`[MM:SS]\` timestamps, and include the \`open_url\` link at the end.` } }],
          },
        };
      }
      if (method === "resources/list") return { jsonrpc: "2.0", id, result: { resources: RESOURCES } };
      if (method === "resources/read") {
        if (params.uri !== "vidleaf://capabilities") throw new Error(`Unknown resource URI: ${params.uri}`);
        const payload = {
          service: "Vidleaf",
          website: this.client.baseUrl,
          platforms: SUPPORTED_PLATFORMS,
          locales: ["zh", "zh-Hant", "en", "es", "ja", "pt-BR"],
          free_caption_reading: true,
          confirmation_gated_asr: true,
          companion_repo: "https://github.com/blackmirror69/vidleaf-open",
          chrome_extension: "https://chromewebstore.google.com/detail/vidleaf-video-reader/hodadogncffpjilbkdaghpaoafmklfdc",
        };
        return { jsonrpc: "2.0", id, result: { contents: [{ uri: params.uri, mimeType: "application/json", text: JSON.stringify(payload, null, 2) }] } };
      }
      return { jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${method}` } };
    } catch (err) {
      return { jsonrpc: "2.0", id, error: { code: -32602, message: err.message || String(err) } };
    }
  }

  async callTool(name, args) {
    try {
      let data;
      if (name === "build_vidleaf_open_link") {
        data = buildOpenUrl(args.url || "", {
          goal: args.goal || "transcript",
          locale: args.locale || "",
          startSeconds: args.start_seconds ?? null,
          baseUrl: this.client.baseUrl,
        });
      } else if (name === "read_video_transcript") {
        data = await this.client.readTranscript(args.url || "", {
          langs: args.langs || null,
          offset: args.offset ?? 0,
          limit: args.limit ?? 300,
          format: args.format || "timestamped",
          locale: args.locale || "",
        });
      } else if (name === "search_video_transcript") {
        data = await this.client.searchTranscript(args.url || "", args.keywords || [], {
          lang: args.lang || "",
          context: args.context ?? 1,
          limit: args.limit ?? 25,
          offset: args.offset ?? 0,
          locale: args.locale || "",
        });
      } else {
        throw new Error(`Unknown tool: ${name}`);
      }
      const res = {
        content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
        isError: data.status === "error",
      };
      if (this.negotiatedProtocol >= "2025-06-18") res.structuredContent = data;
      return res;
    } catch (err) {
      return {
        content: [{ type: "text", text: JSON.stringify({ status: "error", error: err.message || String(err) }) }],
        isError: true,
      };
    }
  }

  serveForever() {
    const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
    rl.on("line", async (raw) => {
      const line = raw.trim();
      if (!line) return;
      let msg;
      try {
        msg = JSON.parse(line);
      } catch {
        process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }) + "\n");
        return;
      }
      const resp = await this.handleMessage(msg);
      if (resp) process.stdout.write(JSON.stringify(resp) + "\n");
    });
  }
}

async function runCli(argv) {
  const { values, positionals } = parseArgs({
    args: argv,
    allowPositionals: true,
    options: {
      help: { type: "boolean", short: "h" },
      version: { type: "boolean", short: "v" },
      stdio: { type: "boolean" },
      "base-url": { type: "string" },
      lang: { type: "string", multiple: true },
      offset: { type: "string", default: "0" },
      limit: { type: "string" },
      format: { type: "string", default: "timestamped" },
      locale: { type: "string", default: "" },
      goal: { type: "string", default: "transcript" },
      start: { type: "string" },
      context: { type: "string", default: "1" },
      json: { type: "boolean" },
    },
  });
  if (values.version) { console.log(`vidleaf-mcp ${VERSION}`); return 0; }
  if (values.help) {
    console.log("Usage: vidleaf-mcp [serve | read <url> | search <url> <kw...> | open <url>] [--format timestamped|markdown|srt|plain|json]");
    return 0;
  }
  const client = new VidleafClient({ baseUrl: values["base-url"] });
  const cmd = positionals[0];
  if (values.stdio || !cmd || cmd === "serve") {
    new McpStdioServer(client).serveForever();
    return 0;
  }
  if (cmd === "open") {
    const res = buildOpenUrl(positionals[1] || "", {
      goal: values.goal,
      locale: values.locale,
      startSeconds: values.start ? Number(values.start) : null,
      baseUrl: client.baseUrl,
    });
    console.log(values.json ? JSON.stringify(res, null, 2) : res.open_url);
    return 0;
  }
  if (cmd === "read") {
    const fmt = values.format === "json" ? "timestamped" : values.format;
    const res = await client.readTranscript(positionals[1] || "", {
      langs: values.lang || null,
      offset: Number(values.offset || 0),
      limit: Number(values.limit || 300),
      format: fmt,
      locale: values.locale,
    });
    if (values.format === "json" || values.json) console.log(JSON.stringify(res, null, 2));
    else if (res.status === "ok") console.log(res.formatted_transcript);
    else { console.error(`[${res.status}] ${res.message || ""}\nOpen in Vidleaf: ${res.open_url}`); return res.status === "asr_confirmation_required" ? 2 : 1; }
    return 0;
  }
  if (cmd === "search") {
    const res = await client.searchTranscript(positionals[1] || "", positionals.slice(2), {
      lang: values.lang?.[0] || "",
      context: Number(values.context || 1),
      limit: Number(values.limit || 25),
      locale: values.locale,
    });
    if (values.json) console.log(JSON.stringify(res, null, 2));
    else if (res.status !== "ok") { console.error(`[${res.status}] ${res.message || ""}\nOpen in Vidleaf: ${res.open_url}`); return 1; }
    else {
      console.log(`Title: ${res.title} (${res.total_hits} hits) — ${res.open_url}`);
      for (const h of res.hits) console.log(`[${h.time}] ${h.text}`);
    }
    return 0;
  }
  throw new Error(`Unknown command: ${cmd}`);
}

const isMain = process.argv[1] && import.meta.url.endsWith(process.argv[1].replace(/\\/g, "/").split("/").pop());
if (isMain) {
  runCli(process.argv.slice(2)).then((code) => { if (code) process.exit(code); }).catch((err) => {
    console.error(`Error: ${err.message || err}`);
    process.exit(1);
  });
}
