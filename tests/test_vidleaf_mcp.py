"""Unit and MCP stdio protocol tests for vidleaf-mcp (zero real network calls)."""

from __future__ import annotations

import io
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vidleaf_mcp.client import VidleafClient, VidleafError
from vidleaf_mcp.server import McpStdioServer
from vidleaf_mcp.tools import TOOLS
from vidleaf_mcp.urls import build_open_url, detect_platform, extract_video_url


class FakeClient(VidleafClient):
    def __init__(self, tracks_present: bool = True) -> None:
        super().__init__(base_url="https://vidleaf.app")
        self.tracks_present = tracks_present
        self.calls: list[tuple[str, str]] = []

    def _request_json(self, method: str, path: str, payload: dict | None = None):
        self.calls.append((method, path))
        if path == "/api/auth/me":
            return {"anonymous": True}
        if path == "/api/jobs":
            return {"job_id": "job123", "video_key": "bilibili_BV1GJ411x7h7", "status": "done"}
        if path.startswith("/api/videos/bilibili_BV1GJ411x7h7/cues"):
            return {
                "video_key": "bilibili_BV1GJ411x7h7",
                "title": "Demo Lecture",
                "url": "https://www.bilibili.com/video/BV1GJ411x7h7",
                "lang": "zh-CN",
                "source": "official",
                "total": 2,
                "next_offset": None,
                "duration_seconds": 120.0,
                "cues": [
                    {"start": 1.5, "end": 4.2, "text": "欢迎来到公开课"},
                    {"start": 65.0, "end": 70.0, "text": "核心结论在这里"},
                ],
            }
        if path == "/api/videos/bilibili_BV1GJ411x7h7":
            tracks = [{"lang": "zh-CN", "source": "official", "count": 2}] if self.tracks_present else []
            return {
                "video_key": "bilibili_BV1GJ411x7h7",
                "meta": {"title": "Demo Lecture", "duration": 120.0, "url": "https://www.bilibili.com/video/BV1GJ411x7h7"},
                "tracks": tracks,
            }
        if path == "/api/search":
            if not self.tracks_present:
                raise VidleafError("该视频没有字幕轨", status_code=404, code="search_no_tracks")
            return {
                "video_key": "bilibili_BV1GJ411x7h7",
                "title": "Demo Lecture",
                "lang": "zh-CN",
                "total": 1,
                "has_more": False,
                "matched": ["核心结论"],
                "missing": [],
                "hits": [{"keyword": "核心结论", "time": "01:05", "start": 65.0, "end": 70.0, "text": "核心结论在这里", "context": "欢迎来到公开课 / 核心结论在这里", "url": ""}],
            }
        raise AssertionError(f"Unexpected path: {path}")


class VidleafMcpTests(unittest.TestCase):
    def test_url_extraction_across_eight_platforms(self) -> None:
        self.assertEqual(extract_video_url("BV1GJ411x7h7"), "https://www.bilibili.com/video/BV1GJ411x7h7")
        douyin = extract_video_url("7.43 复制打开抖音，看看【作品】https://v.douyin.com/iYAbCdEf/ 快来！")
        self.assertEqual(douyin, "https://v.douyin.com/iYAbCdEf/")
        self.assertEqual(detect_platform(douyin), "douyin")
        xhs = extract_video_url("小红书分享 http://xhslink.com/a/123456，复制本条信息")
        self.assertEqual(xhs, "http://xhslink.com/a/123456")
        self.assertEqual(detect_platform(xhs), "xiaohongshu")
        self.assertEqual(detect_platform("https://www.rednote.com/explore/665544332211009988776655"), "xiaohongshu")
        self.assertEqual(detect_platform("https://fb.watch/xyz123/"), "facebook")
        self.assertEqual(detect_platform("https://x.com/OpenAI/status/1800000000000000000"), "x")
        tt = extract_video_url("Check out this TikTok https://vm.tiktok.com/ZMabcdefg/!")
        self.assertEqual(tt, "https://vm.tiktok.com/ZMabcdefg/")
        self.assertEqual(detect_platform(tt), "tiktok")
        self.assertEqual(detect_platform("https://www.tiktok.com/@creator/video/7300000000000000001"), "tiktok")
        self.assertEqual(detect_platform("https://vimeo.com/76979871"), "vimeo")
        self.assertEqual(detect_platform("https://player.vimeo.com/video/76979871"), "vimeo")
        # CJK-glued BV/av IDs, glued trailing Chinese/brackets, schemeless URLs, and bilibili:// deep links
        self.assertEqual(extract_video_url("帮我读这个BV1GJ411x7h7视频"), "https://www.bilibili.com/video/BV1GJ411x7h7")
        self.assertEqual(extract_video_url("看下BV1GJ411x7h7?p=3第三集"), "https://www.bilibili.com/video/BV1GJ411x7h7?p=3")
        self.assertEqual(extract_video_url("总结av170001的内容"), "https://www.bilibili.com/video/av170001")
        self.assertEqual(extract_video_url("https://v.douyin.com/iYAbCdEf/复制此链接打开抖音"), "https://v.douyin.com/iYAbCdEf/")
        self.assertEqual(extract_video_url("[B站公开课](https://b23.tv/abc123)"), "https://b23.tv/abc123")
        self.assertEqual(extract_video_url("bilibili.com/video/BV1GJ411x7h7?p=2"), "https://bilibili.com/video/BV1GJ411x7h7?p=2")
        self.assertEqual(extract_video_url("youtu.be/UF8uR6Z6KLc?t=45"), "https://youtu.be/UF8uR6Z6KLc?t=45")
        b64_awaken = "eyJvcGVuX2FwcF91cmwiOiJodHRwczovL3d3dy5iaWxpYmlsaS5jb20vdmlkZW8vQlYxR0o0MTF4N2g3P3A9NCJ9"
        self.assertEqual(
            extract_video_url(f"bilibili://video/BV1GJ411x7h7?h5awaken={b64_awaken}&start_progress=65000"),
            "https://www.bilibili.com/video/BV1GJ411x7h7?p=4&t=65",
        )
        self.assertEqual(extract_video_url("bilibili://video/170001?p=2"), "https://www.bilibili.com/video/av170001?p=2")

    def test_build_open_url_and_domain_swap(self) -> None:
        res = build_open_url("https://www.youtube.com/watch?v=UF8uR6Z6KLc", goal="summary", locale="en", start_seconds=90)
        self.assertEqual(res["platform"], "youtube")
        self.assertIn("goal=summary", res["open_url"])
        self.assertIn("locale=en", res["open_url"])
        self.assertEqual(res["domain_swap_url"], "https://vidleaf.app/watch?v=UF8uR6Z6KLc&t=90")

    def test_tdqs_schema_coverage(self) -> None:
        manifest = json.loads((ROOT / "js" / "tools.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["tools"], TOOLS)
        for tool in TOOLS:
            self.assertTrue(tool.get("description") and len(tool["description"]) > 80)
            self.assertIn("annotations", tool)
            for k, prop in tool["inputSchema"]["properties"].items():
                self.assertTrue(prop.get("description"), f"Missing input description on {tool['name']}.{k}")
            for k, prop in tool["outputSchema"]["properties"].items():
                self.assertTrue(prop.get("description"), f"Missing output description on {tool['name']}.{k}")

    def test_mcp_stdio_roundtrip_and_no_caption_fallback(self) -> None:
        srv = McpStdioServer(client=FakeClient(tracks_present=True))
        stdin = io.StringIO(
            "\n".join(
                json.dumps(m)
                for m in [
                    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                    {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "read_video_transcript", "arguments": {"url": "BV1GJ411x7h7", "format": "markdown"}}},
                    {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "search_video_transcript", "arguments": {"url": "BV1GJ411x7h7", "keywords": ["核心结论"]}}},
                ]
            )
            + "\n"
        )
        stdout = io.StringIO()
        srv.serve_forever(stdin=stdin, stdout=stdout)
        responses = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
        self.assertEqual(len(responses), 4)
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(len(responses[1]["result"]["tools"]), 3)
        read_res = responses[2]["result"]["structuredContent"]
        self.assertEqual(read_res["status"], "ok")
        self.assertIn("01:05", read_res["formatted_transcript"])
        self.assertEqual(responses[3]["result"]["structuredContent"]["total_hits"], 1)

        srv_nocap = McpStdioServer(client=FakeClient(tracks_present=False))
        r_nocap = srv_nocap.handle_message(
            {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "read_video_transcript", "arguments": {"url": "BV1GJ411x7h7"}}}
        )
        assert r_nocap is not None
        self.assertEqual(r_nocap["result"]["structuredContent"]["status"], "asr_confirmation_required")
        self.assertIn("https://vidleaf.app/open?url=", r_nocap["result"]["structuredContent"]["open_url"])


if __name__ == "__main__":
    unittest.main()
