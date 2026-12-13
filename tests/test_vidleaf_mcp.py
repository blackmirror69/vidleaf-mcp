"""Unit and MCP stdio protocol tests for vidleaf-mcp v1.3.0 (zero real network calls)."""

from __future__ import annotations

import io
import json
import pathlib
import sys
import unittest
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vidleaf_mcp import __version__
from vidleaf_mcp.client import VidleafClient, VidleafError
from vidleaf_mcp.server import PROMPTS, RESOURCES, McpStdioServer
from vidleaf_mcp.tools import TOOLS
from vidleaf_mcp.urls import SUPPORTED_PLATFORMS, build_open_url, detect_platform, extract_video_url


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
    def test_existing_eight_platforms_and_app_deep_links(self) -> None:
        self.assertEqual(len(SUPPORTED_PLATFORMS), 14)
        self.assertEqual(extract_video_url("BV1GJ411x7h7"), "https://www.bilibili.com/video/BV1GJ411x7h7")
        douyin = extract_video_url("7.43 复制打开抖音，看看【作品】https://v.douyin.com/iYAbCdEf/ 快来！")
        self.assertEqual(douyin, "https://v.douyin.com/iYAbCdEf/")
        self.assertEqual(detect_platform(douyin), "douyin")
        dy_modal = extract_video_url("看看 https://www.douyin.com/jingxuan/search/人工智能?aid=1&modal_id=7380000000000000001复制此链接打开")
        self.assertEqual(dy_modal, "https://www.douyin.com/jingxuan/search/人工智能?aid=1&modal_id=7380000000000000001")
        self.assertEqual(detect_platform(dy_modal), "douyin")
        self.assertEqual(
            extract_video_url("www.douyin.com/search/大模型?modal_id=7380000000000000001看一看"),
            "https://www.douyin.com/search/大模型?modal_id=7380000000000000001",
        )
        xhs = extract_video_url("小红书分享 http://xhslink.com/a/123456，复制本条信息")
        self.assertEqual(xhs, "http://xhslink.com/a/123456")
        self.assertEqual(detect_platform(xhs), "xiaohongshu")
        self.assertEqual(detect_platform("https://www.rednote.com/explore/665544332211009988776655"), "xiaohongshu")
        self.assertEqual(detect_platform("https://fb.watch/xyz123/"), "facebook")
        self.assertEqual(detect_platform("https://x.com/OpenAI/status/1800000000000000000"), "x")
        tt = extract_video_url("Check out this TikTok https://vm.tiktok.com/ZMabcdefg/!")
        self.assertEqual(tt, "https://vm.tiktok.com/ZMabcdefg/")
        self.assertEqual(detect_platform(tt), "tiktok")
        self.assertEqual(detect_platform("https://vimeo.com/76979871"), "vimeo")
        self.assertEqual(detect_platform("https://player.vimeo.com/video/76979871"), "vimeo")
        self.assertEqual(extract_video_url("帮我读这个BV1GJ411x7h7视频"), "https://www.bilibili.com/video/BV1GJ411x7h7")
        self.assertEqual(extract_video_url("看下BV1GJ411x7h7?p=3第三集"), "https://www.bilibili.com/video/BV1GJ411x7h7?p=3")
        self.assertEqual(extract_video_url("总结av170001的内容"), "https://www.bilibili.com/video/av170001")
        self.assertEqual(extract_video_url("[B站公开课](https://b23.tv/abc123)"), "https://b23.tv/abc123")
        self.assertEqual(extract_video_url("bilibili.com/video/BV1GJ411x7h7?p=2"), "https://bilibili.com/video/BV1GJ411x7h7?p=2")
        self.assertEqual(extract_video_url("youtu.be/UF8uR6Z6KLc?t=45"), "https://youtu.be/UF8uR6Z6KLc?t=45")
        b64_awaken = "eyJvcGVuX2FwcF91cmwiOiJodHRwczovL3d3dy5iaWxpYmlsaS5jb20vdmlkZW8vQlYxR0o0MTF4N2g3P3A9NCJ9"
        self.assertEqual(
            extract_video_url(f"bilibili://video/BV1GJ411x7h7?h5awaken={b64_awaken}&start_progress=65000"),
            "https://www.bilibili.com/video/BV1GJ411x7h7?p=4&t=65",
        )
        self.assertEqual(extract_video_url("bilibili://video/170001?p=2"), "https://www.bilibili.com/video/av170001?p=2")
        self.assertEqual(extract_video_url("看bilibili://bangumi/season/ep823456番剧"), "https://www.bilibili.com/bangumi/play/ep823456")
        self.assertEqual(extract_video_url("biliintl://video/2049123456?locale=en_US"), "https://www.bilibili.tv/en/video/2049123456")
        self.assertEqual(detect_platform("https://www.bilibili.tv/en/video/2049123456"), "bilibili")

    def test_six_new_podcast_and_video_platforms(self) -> None:
        xyz = extract_video_url("收听小宇宙 xiaoyuzhoufm.com/episode/65a1b2c3d4e5f60718293a4b不错")
        self.assertEqual(xyz, "https://xiaoyuzhoufm.com/episode/65a1b2c3d4e5f60718293a4b")
        self.assertEqual(detect_platform(xyz), "xiaoyuzhou")
        self.assertEqual(detect_platform("https://www.xiaoyuzhoufm.com/podcast/65a1b2c3d4e5f60718293a4b"), "unknown")

        self.assertEqual(detect_platform("https://www.ximalaya.com/sound/567890123"), "ximalaya")
        self.assertEqual(detect_platform("https://m.ximalaya.com/shangye/123456/7890123"), "ximalaya")
        self.assertEqual(detect_platform(extract_video_url("喜马拉雅 xima.tv/AbCd123听一下")), "ximalaya")
        self.assertEqual(detect_platform("https://www.ximalaya.com/album/123456.xml"), "podcastrss")

        ap = extract_video_url("听播客 https://podcasts.apple.com/cn/podcast/故事fm/id1234567890?i=1000654321000复制打开")
        self.assertEqual(ap, "https://podcasts.apple.com/cn/podcast/故事fm/id1234567890?i=1000654321000")
        self.assertEqual(detect_platform(ap), "applepodcasts")
        ap_bare = extract_video_url("podcasts.apple.com/cn/podcast/故事fm/id1234567890?i=1000654321000分享")
        self.assertEqual(ap_bare, "https://podcasts.apple.com/cn/podcast/故事fm/id1234567890?i=1000654321000")
        self.assertEqual(detect_platform("https://itunes.apple.com/us/podcast/id1545953110"), "applepodcasts")

        rss_ep = extract_video_url("订阅 feeds.megaphone.fm/hubermanlab#vidleaf_ep=0123456789abcdef听这集")
        self.assertEqual(rss_ep, "https://feeds.megaphone.fm/hubermanlab#vidleaf_ep=0123456789abcdef")
        self.assertEqual(detect_platform(rss_ep), "podcastrss")
        for feed in (
            "https://anchor.fm/s/1a2b3c/podcast/rss",
            "https://api.substack.com/feed/podcast/12345.rss",
            "https://www.omnycontent.com/d/playlist/aa-bb/cc-dd/podcast.rss",
            "https://example.org/podcast/feed",
        ):
            self.assertEqual(detect_platform(feed), "podcastrss", feed)
        for non_rss in (
            "https://example.org/sitemap.xml",
            "https://example.org/manifest.xml",
            "https://pan.baidu.com/feed.xml",
            "https://vidleaf.app/feed.xml",
            "http://127.0.0.1/feed.xml",
        ):
            self.assertEqual(detect_platform(non_rss), "unknown", non_rss)
        self.assertNotEqual(detect_platform("https://www.youtube.com/feed.xml"), "podcastrss")

        self.assertEqual(detect_platform("https://www.toutiao.com/video/7380000000000000001/"), "toutiao")
        self.assertEqual(detect_platform("https://m.toutiao.com/is/iYAbCdEf/"), "toutiao")
        self.assertEqual(detect_platform("https://www.ixigua.com/7380000000000000001"), "toutiao")
        self.assertEqual(detect_platform(extract_video_url("西瓜视频 v.ixigua.com/iYAbCdEf/看一看")), "toutiao")
        self.assertEqual(detect_platform("https://www.toutiao.com/article/7380000000000000001/"), "unknown")

        for cctv_url in (
            "https://tv.cctv.com/2026/12/01/VIDE1234567890123456.shtml",
            "https://tv.cctv.com/v/v1/VIDE1234567890123456.html",
            "https://news.cctv.com/2026/12/01/ARTI1234567890123456.shtml",
            "https://tv.cntv.cn/video/C10313/0123456789abcdef0123456789abcdef",
            "https://app.cctv.com/special/m/livevod/index.html?guid=0123456789abcdef0123456789abcdef",
        ):
            self.assertEqual(detect_platform(cctv_url), "cctv", cctv_url)
        self.assertEqual(detect_platform("https://tv.cctv.com/live/cctv13/"), "unknown")

    def test_single_hop_redirectors_and_domain_swap(self) -> None:
        target = "https://www.bilibili.com/video/BV1GJ411x7h7"
        enc = quote(target, safe="")
        for redir in (
            f"https://link.zhihu.com/?target={enc}",
            f"https://link.juejin.cn/?target={enc}",
            f"https://link.csdn.net/?target={enc}",
            f"https://link.wtturl.cn/?target={enc}",
            f"https://link.jianshu.com/?t={enc}",
            f"https://c.pc.qq.com/middlem.html?pfurl={enc}",
            f"https://weixin110.qq.com/cgi-bin/mmspamsupport-bin/newredirectconfirmcgi?url={enc}",
            f"https://weibo.cn/sinaurl?u={enc}",
            f"https://www.google.com/url?q={enc}",
            f"https://www.youtube.com/redirect?q={enc}",
            f"https://l.facebook.com/l.php?u={enc}",
            f"https://lm.facebook.com/l.php?u={enc}",
            f"https://out.reddit.com/?url={enc}",
            f"https://t.umblr.com/redirect?z={enc}",
            f"https://ref.gamer.com.tw/redir.php?url={enc}",
        ):
            self.assertEqual(extract_video_url(redir), target, redir)
            self.assertEqual(detect_platform(redir), "bilibili", redir)

        nested = f"https://link.zhihu.com/?target={quote(f'https://link.juejin.cn/?target={enc}', safe='')}"
        self.assertEqual(detect_platform(nested), "unknown")

        res = build_open_url("https://www.youtube.com/watch?v=UF8uR6Z6KLc", goal="summary", locale="en", start_seconds=90)
        self.assertEqual(res["platform"], "youtube")
        self.assertIn("goal=summary", res["open_url"])
        self.assertIn("locale=en", res["open_url"])
        self.assertEqual(res["domain_swap_url"], "https://vidleaf.app/watch?v=UF8uR6Z6KLc&t=90")

        dy_swap = build_open_url("https://www.douyin.com/video/7380000000000000001")
        self.assertEqual(dy_swap["domain_swap_url"], "https://vidleaf.app/video/7380000000000000001")

        fb_swap = build_open_url("https://www.facebook.com/watch?v=10156049485672318")
        self.assertEqual(fb_swap["domain_swap_url"], "https://vidleaf.app/watch?v=10156049485672318")

    def test_tdqs_schema_and_version_parity(self) -> None:
        self.assertEqual(__version__, "1.3.0")
        manifest = json.loads((ROOT / "js" / "tools.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["tools"], TOOLS)
        self.assertEqual(manifest["prompts"], PROMPTS)
        self.assertEqual(manifest["resources"], RESOURCES)
        for pkg_file in ("package.json", "manifest.json", "server.json"):
            data = json.loads((ROOT / pkg_file).read_text(encoding="utf-8"))
            self.assertEqual(data["version"], "1.3.0", pkg_file)
        srv_json = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
        self.assertEqual([p["registryType"] for p in srv_json["packages"]], ["pypi", "npm", "mcpb"])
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
                    {"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "vidleaf://capabilities"}},
                ]
            )
            + "\n"
        )
        stdout = io.StringIO()
        srv.serve_forever(stdin=stdin, stdout=stdout)
        responses = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
        self.assertEqual(len(responses), 5)
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(responses[0]["result"]["serverInfo"]["version"], "1.3.0")
        self.assertEqual(len(responses[1]["result"]["tools"]), 3)
        read_res = responses[2]["result"]["structuredContent"]
        self.assertEqual(read_res["status"], "ok")
        self.assertIn("01:05", read_res["formatted_transcript"])
        self.assertEqual(responses[3]["result"]["structuredContent"]["total_hits"], 1)
        caps = json.loads(responses[4]["result"]["contents"][0]["text"])
        self.assertEqual(len(caps["platforms"]), 14)

        srv_nocap = McpStdioServer(client=FakeClient(tracks_present=False))
        r_nocap = srv_nocap.handle_message(
            {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "read_video_transcript", "arguments": {"url": "BV1GJ411x7h7"}}}
        )
        assert r_nocap is not None
        self.assertEqual(r_nocap["result"]["structuredContent"]["status"], "asr_confirmation_required")
        self.assertIn("https://vidleaf.app/open?url=", r_nocap["result"]["structuredContent"]["open_url"])


if __name__ == "__main__":
    unittest.main()
