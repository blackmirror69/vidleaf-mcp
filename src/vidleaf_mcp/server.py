"""Standard MCP JSON-RPC 2.0 stdio server (2024-11-05 / 2025-03-26 / 2025-06-18)."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from . import __version__
from .client import VidleafClient, VidleafError
from .tools import TOOLS
from .urls import SUPPORTED_PLATFORMS, build_open_url

SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")

PROMPTS = [
    {
        "name": "summarize-video-with-citations",
        "title": "Summarize Video with Timestamp Citations",
        "description": "Read a video or podcast transcript via Vidleaf and produce chapter takeaways with verifiable timestamps.",
        "arguments": [
            {
                "name": "url",
                "description": (
                    "Public YouTube, Bilibili, TikTok, Vimeo, Douyin, Xiaohongshu, Facebook, X, "
                    "Xiaoyuzhou, Ximalaya, Apple Podcasts, Podcast RSS, Toutiao/Xigua, or CCTV URL."
                ),
                "required": True,
            },
        ],
    },
]

RESOURCES = [
    {
        "uri": "vidleaf://capabilities",
        "name": "Vidleaf Platform & Allowance Capabilities",
        "description": "Supported platforms, 6 UI locales, free caption reading vs confirmation-gated ASR rules.",
        "mimeType": "application/json",
    },
]


class McpStdioServer:
    def __init__(self, client: VidleafClient | None = None) -> None:
        self.client = client or VidleafClient()
        self.negotiated_protocol = "2025-06-18"

    def handle_message(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method")
        msg_id = msg.get("id")
        params = msg.get("params") or {}

        if msg_id is None:
            return None

        try:
            if method == "initialize":
                requested = str(params.get("protocolVersion") or "2025-06-18")
                self.negotiated_protocol = requested if requested in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[0]
                return self._ok(
                    msg_id,
                    {
                        "protocolVersion": self.negotiated_protocol,
                        "capabilities": {
                            "tools": {"listChanged": False},
                            "prompts": {"listChanged": False},
                            "resources": {"subscribe": False, "listChanged": False},
                        },
                        "serverInfo": {"name": "vidleaf-mcp", "version": __version__},
                        "instructions": (
                            "Use Vidleaf tools to fetch timestamped transcripts (including free Podcasting 2.0 "
                            "<podcast:transcript> tracks), search exact quotes, or build https://vidleaf.app/open?url=... "
                            "deep-reading and confirmation-gated speech transcription handoff links across 14 platforms: "
                            "YouTube, Bilibili, TikTok, Vimeo, Facebook, Douyin, Xiaohongshu, X (Twitter), Xiaoyuzhou, "
                            "Ximalaya, Apple Podcasts, public Podcast RSS, Toutiao/Xigua, and CCTV."
                        ),
                    },
                )
            if method == "ping":
                return self._ok(msg_id, {})
            if method == "tools/list":
                return self._ok(msg_id, {"tools": TOOLS})
            if method == "tools/call":
                return self._ok(msg_id, self._call_tool(params.get("name", ""), params.get("arguments") or {}))
            if method == "prompts/list":
                return self._ok(msg_id, {"prompts": PROMPTS})
            if method == "prompts/get":
                return self._ok(msg_id, self._get_prompt(params.get("name", ""), params.get("arguments") or {}))
            if method == "resources/list":
                return self._ok(msg_id, {"resources": RESOURCES})
            if method == "resources/read":
                return self._ok(msg_id, self._read_resource(params.get("uri", "")))
            return self._err(msg_id, -32601, f"Method not found: {method}")
        except ValueError as exc:
            return self._err(msg_id, -32602, str(exc))
        except Exception as exc:
            return self._err(msg_id, -32603, str(exc))

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        try:
            if name == "build_vidleaf_open_link":
                data = build_open_url(
                    args.get("url", ""),
                    goal=args.get("goal") or "transcript",
                    locale=args.get("locale") or "",
                    start_seconds=args.get("start_seconds"),
                    base_url=self.client.base_url,
                )
            elif name == "read_video_transcript":
                data = self.client.read_transcript(
                    args.get("url", ""),
                    langs=args.get("langs"),
                    offset=int(args.get("offset", 0)),
                    limit=int(args.get("limit", 300)),
                    output_format=args.get("format") or "timestamped",
                    locale=args.get("locale") or "",
                )
            elif name == "search_video_transcript":
                data = self.client.search_transcript(
                    args.get("url", ""),
                    args.get("keywords") or [],
                    lang=args.get("lang") or "",
                    context=int(args.get("context", 1)),
                    limit=int(args.get("limit", 25)),
                    offset=int(args.get("offset", 0)),
                    locale=args.get("locale") or "",
                )
            else:
                raise ValueError(f"Unknown tool: {name}")
        except (ValueError, VidleafError) as exc:
            return {
                "content": [{"type": "text", "text": json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False)}],
                "isError": True,
            }

        res: dict[str, Any] = {
            "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}],
            "isError": data.get("status") == "error",
        }
        if self.negotiated_protocol >= "2025-06-18":
            res["structuredContent"] = data
        return res

    def _get_prompt(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name != "summarize-video-with-citations":
            raise ValueError(f"Unknown prompt: {name}")
        url = args.get("url") or "<VIDEO_URL>"
        return {
            "description": "Summarize video transcript with timestamp citations and Vidleaf deep-reader link.",
            "messages": [
                {
                    "role": "user",
                    "content": {
                        "type": "text",
                        "text": (
                            f"Call `read_video_transcript` on {url}. Summarize the core chapters and arguments "
                            "with exact `[MM:SS]` timestamps, and include the `open_url` link at the end so I "
                            "can verify quotes or trigger speech-to-text if the video has no captions."
                        ),
                    },
                }
            ],
        }

    def _read_resource(self, uri: str) -> dict[str, Any]:
        if uri != "vidleaf://capabilities":
            raise ValueError(f"Unknown resource URI: {uri}")
        payload = {
            "service": "Vidleaf",
            "website": self.client.base_url,
            "platforms": list(SUPPORTED_PLATFORMS),
            "locales": ["zh", "zh-Hant", "en", "es", "ja", "pt-BR"],
            "free_caption_reading": True,
            "confirmation_gated_asr": True,
            "companion_repo": "https://github.com/blackmirror69/vidleaf-open",
            "chrome_extension": "https://chromewebstore.google.com/detail/vidleaf-video-reader/hodadogncffpjilbkdaghpaoafmklfdc",
        }
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(payload, indent=2)}]}

    @staticmethod
    def _ok(msg_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    @staticmethod
    def _err(msg_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}

    def serve_forever(self, stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
        inp = stdin or sys.stdin
        out = stdout or sys.stdout
        for raw_line in inp:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                resp = self._err(None, -32700, "Parse error")
                out.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out.flush()
                continue
            resp = self.handle_message(msg)
            if resp is not None:
                out.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out.flush()
