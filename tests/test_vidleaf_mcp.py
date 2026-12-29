"""Unit and MCP stdio protocol tests for vidleaf-mcp v1.6.0 (zero real network calls)."""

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
from vidleaf_mcp.urls import (
    SELF_HOSTS,
    SUPPORTED_PLATFORMS,
    build_open_url,
    detect_platform,
    extract_video_url,
    is_tiktok_app_promo_url,
    normalize_video_url,
)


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

    def test_v140_share_aliases_filmot_bare_yt_and_paste_repairs(self) -> None:
        # 1. Official Douyin Jingxuan & Xigua share aliases (#1199, #1225)
        for raw in (
            "https://jingxuan.douyin.com/m/video/7382910485738291048",
            "https://jingxuan.douyin.com/m/video/7382910485738291048/",
            "jingxuan.douyin.com/m/video/7382910485738291048",
            "复制打开抖音 jingxuan.douyin.com/m/video/7382910485738291048/ 看看",
            "https://iesdouyin.com/xg/video/7382910485738291048",
            "https://www.iesdouyin.com/xg/video/7382910485738291048/",
            "www.iesdouyin.com/xg/video/7382910485738291048",
        ):
            self.assertEqual(extract_video_url(raw), "https://www.douyin.com/video/7382910485738291048", raw)
            self.assertEqual(normalize_video_url(raw), "https://www.douyin.com/video/7382910485738291048", raw)
        self.assertEqual(detect_platform("https://jingxuan.douyin.com/m/video/7382910485738291048"), "douyin")
        self.assertEqual(detect_platform("https://jingxuan.douyin.com/search/ai"), "douyin")
        self.assertEqual(detect_platform("https://iesdouyin.com/xg/video/7382910485738291048"), "douyin")
        self.assertEqual(
            extract_video_url("https://iesdouyin.com/xg/video/0123456789"),
            "https://iesdouyin.com/xg/video/0123456789",
        )

        # 2. Ximalaya Gatekeeper podcast share links (#1216)
        xm_expected = "https://www.ximalaya.com/sound/956291436"
        xm_gatekeeper = "https://m.ximalaya.com/gatekeeper/podcast-share/sound/956291436?uid=123&srcId=42"
        xm_jt = f"https://www.ximalaya.com/jt/new_share?rowkey=example&jt={quote(xm_gatekeeper, safe='')}"
        for raw in (
            xm_gatekeeper,
            "https://www.ximalaya.com/gatekeeper/podcast-share/sound/956291436/",
            "https://mobile.ximalaya.com/gatekeeper/podcast-share/sound/956291436",
            "https://ximalaya.com/gatekeeper/podcast-share/sound/956291436/",
            "收听播客 m.ximalaya.com/gatekeeper/podcast-share/sound/956291436 精彩节目",
            xm_jt,
        ):
            self.assertEqual(extract_video_url(raw), xm_expected, raw)
            self.assertEqual(normalize_video_url(raw), xm_expected, raw)
            self.assertEqual(detect_platform(extract_video_url(raw)), "ximalaya", raw)
        self.assertEqual(detect_platform(xm_gatekeeper), "ximalaya")
        self.assertEqual(detect_platform(xm_jt), "ximalaya")
        for non_track in (
            "https://m.ximalaya.com/gatekeeper/podcast-share/album/116203711?srcId=956291436",
            "https://m.ximalaya.com/selfshare/album/116203711",
            f"https://www.ximalaya.com/jt/new_share?jt={quote('https://m.ximalaya.com/gatekeeper/podcast-share/album/116203711', safe='')}",
            f"https://www.ximalaya.com/jt/new_share?jt={quote('https://m.ximalaya.com:invalid/gatekeeper/podcast-share/sound/956291436', safe='')}",
            f"https://www.ximalaya.com/jt/new_share?jt={quote('https://user:pass@m.ximalaya.com/gatekeeper/podcast-share/sound/956291436', safe='')}",
            "https://m.ximalaya.com/gatekeeper/podcast-share/sound/00",
        ):
            self.assertEqual(detect_platform(non_track), "unknown", non_track)

        # 3. Filmot video wrapper & bare YouTube root IDs (#1185)
        for raw in (
            "https://filmot.com/video/dQw4w9WgXcQ",
            "https://www.filmot.com/sidebyside/dQw4w9WgXcQ/en",
            "filmot.com/video/dQw4w9WgXcQ/0",
            "w w w.filmot.com/sidebyside/dQw4w9WgXcQ",
            "https://youtube.com/dQw4w9WgXcQ",
            "https://www.youtube.com/dQw4w9WgXcQ/",
            "https://m.youtube.com/dQw4w9WgXcQ",
            "youtube.com/dQw4w9WgXcQ",
        ):
            self.assertEqual(extract_video_url(raw), "https://www.youtube.com/watch?v=dQw4w9WgXcQ", raw)
            self.assertEqual(normalize_video_url(raw), "https://www.youtube.com/watch?v=dQw4w9WgXcQ", raw)
        self.assertEqual(detect_platform("https://filmot.com/video/dQw4w9WgXcQ"), "youtube")
        self.assertEqual(detect_platform("https://www.filmot.com/sidebyside/dQw4w9WgXcQ/en"), "youtube")
        for bad_filmot in (
            "https://filmot.com/video/dQw4w9WgXcQ/../evil",
            "https://filmot.com/video/aaaaaaaaaaa/../dQw4w9WgXcQ",
            "https://filmot.com/video/BV1GJ411x7h",
            "https://filmot.com/search?q=test",
            "https://filmot.com/feed.xml",
        ):
            self.assertEqual(detect_platform(bad_filmot), "unknown", bad_filmot)
        for non_bare_yt in (
            "https://www.youtube.com/attribution",
            "https://www.youtube.com/feed",
            "https://www.youtube.com/account",
            "https://www.youtube.com/podcasts",
            "https://www.youtube.com/BV1GJ411x7h",
            "https://www.youtube.com/dQw4w9WgXcQ?v=UF8uR6Z6KLc",
        ):
            self.assertEqual(extract_video_url(non_bare_yt), non_bare_yt, non_bare_yt)

        # 4. Clipped schemes, accidental host spaces & glued double-paste URLs (#1183, #1190)
        self.assertEqual(extract_video_url("ttps://youtu.be/dQw4w9WgXcQ"), "https://youtu.be/dQw4w9WgXcQ")
        self.assertEqual(extract_video_url("tps://www.bilibili.com/video/BV1GJ411x7h7"), "https://www.bilibili.com/video/BV1GJ411x7h7")
        self.assertEqual(extract_video_url("://www.youtube.com/watch?v=dQw4w9WgXcQ"), "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertEqual(extract_video_url("ttp://www.bilibili.com/video/BV1GJ411x7h7"), "http://www.bilibili.com/video/BV1GJ411x7h7")
        self.assertEqual(extract_video_url("ttps://example.org/podcast/feed.xml"), "https://example.org/podcast/feed.xml")
        with self.assertRaises(ValueError):
            extract_video_url("ttps://example.com/not-a-video")

        spaced_cases = (
            ("w w w.youtube.com/watch?v=dQw4w9WgXcQ", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
            ("https://www. bilibili.com/video/BV1GJ411x7h7", "https://www.bilibili.com/video/BV1GJ411x7h7"),
            ("m. youtube.com/watch?v=dQw4w9WgXcQ", "https://m.youtube.com/watch?v=dQw4w9WgXcQ"),
            ("v. douyin.com/iYAbCdEf/", "https://v.douyin.com/iYAbCdEf/"),
            ("podcasts. apple.com/us/podcast/huberman-lab/id1545953110?i=1000654321000", "https://podcasts.apple.com/us/podcast/huberman-lab/id1545953110?i=1000654321000"),
            ("music. youtube.com/watch?v=dQw4w9WgXcQ", "https://music.youtube.com/watch?v=dQw4w9WgXcQ"),
            ("jingxuan. douyin.com/m/video/7382910485738291048", "https://www.douyin.com/video/7382910485738291048"),
        )
        for raw, expected in spaced_cases:
            self.assertEqual(extract_video_url(raw), expected, raw)
            self.assertEqual(normalize_video_url(raw), expected, raw)

        glued_cases = (
            (
                "https://www.bilibili.com/video/BV1GJ411x7h7https://www.bilibili.com/video/BV1GJ411x7h7",
                "https://www.bilibili.com/video/BV1GJ411x7h7",
            ),
            (
                "https://youtu.be/dQw4w9WgXcQhttps://youtu.be/jNQXAC9IVRw",
                "https://youtu.be/dQw4w9WgXcQ",
            ),
            (
                "https://www.douyin.com/video/7382910485738291048https://www.douyin.com/video/7382910485738291049",
                "https://www.douyin.com/video/7382910485738291048",
            ),
            (
                "https://jingxuan.douyin.com/m/video/7382910485738291048https://youtu.be/dQw4w9WgXcQ",
                "https://www.douyin.com/video/7382910485738291048",
            ),
        )
        for raw, expected in glued_cases:
            self.assertEqual(extract_video_url(raw), expected, raw)
            self.assertEqual(normalize_video_url(raw), expected, raw)

    def test_v150_rednote_feishu_x_mediaviewer_tiktok_promo_bv1_and_self_hosts(self) -> None:
        # P1-1: RedNote r.rednote.com/o/<id> short links & www. host typo normalization (#1284)
        for raw in (
            "https://r.rednote.com/o/2fK8x9A",
            "https://r.rednote.com/o/2fK8x9A/",
            "http://r.rednote.com/o/2fK8x9A",
            "r.rednote.com/o/2fK8x9A",
            "小红书分享 r.rednote.com/o/2fK8x9A 复制打开",
            "https://www.r.rednote.com/o/2fK8x9A",
            "www.r.rednote.com/o/2fK8x9A/",
            "https://www.rednote.com/o/2fK8x9A",
            "www.rednote.com/o/2fK8x9A/",
            "r. rednote.com/o/2fK8x9A",
        ):
            self.assertEqual(extract_video_url(raw), "https://r.rednote.com/o/2fK8x9A", raw)
            self.assertEqual(normalize_video_url(raw), "https://r.rednote.com/o/2fK8x9A", raw)
            self.assertEqual(detect_platform(extract_video_url(raw)), "xiaohongshu", raw)
        self.assertEqual(detect_platform("https://www.r.rednote.com/o/2fK8x9A"), "xiaohongshu")
        self.assertEqual(detect_platform("https://www.rednote.com/o/2fK8x9A"), "xiaohongshu")
        for bad_rednote in (
            "https://r.rednote.com/",
            "https://r.rednote.com/feed.xml",
            "https://r.rednote.com/o/bad_underscore",
            "https://www.r.rednote.com:8443/o/2fK8x9A",
            "https://www.rednote.com:8443/o/2fK8x9A",
            "https://user:pass@www.r.rednote.com/o/2fK8x9A",
        ):
            self.assertEqual(detect_platform(bad_rednote), "unknown", bad_rednote)
        self.assertEqual(
            extract_video_url("https://www.r.rednote.com:8443/o/2fK8x9A"),
            "https://www.r.rednote.com:8443/o/2fK8x9A",
        )

        # P1-2: Feishu safety interstitial redirector (#1284)
        bili_target = "https://www.bilibili.com/video/BV1GJ411x7h7"
        enc_bili = quote(bili_target, safe="")
        for feishu_u in (
            f"https://security.feishu.cn/link/safety?target={enc_bili}",
            f"https://security.feishu.cn/link/safety/?target={enc_bili}&scene=messenger",
            f"飞书文档 security.feishu.cn/link/safety?target={enc_bili} 点击打开",
        ):
            self.assertEqual(extract_video_url(feishu_u), bili_target, feishu_u)
            self.assertEqual(detect_platform(extract_video_url(feishu_u)), "bilibili", feishu_u)
        self.assertEqual(detect_platform(f"https://security.feishu.cn/link/safety?target={enc_bili}"), "bilibili")
        self.assertEqual(detect_platform(f"https://security.feishu.cn/other?target={enc_bili}"), "unknown")

        # P1-3: X /status/<id>/mediaViewer normalization & non-video rejection (#1284)
        for raw_x, expected_x, expected_swap in (
            (
                "https://x.com/OpenAI/status/1800000000000000000/mediaViewer",
                "https://x.com/OpenAI/status/1800000000000000000",
                "https://vidleaf.app/OpenAI/status/1800000000000000000",
            ),
            (
                "https://twitter.com/OpenAI/statuses/1800000000000000000/mediaViewer/",
                "https://x.com/OpenAI/status/1800000000000000000",
                "https://vidleaf.app/OpenAI/status/1800000000000000000",
            ),
            (
                "https://x.com/i/status/1800000000000000000/mediaViewer",
                "https://x.com/i/status/1800000000000000000",
                "https://vidleaf.app/i/status/1800000000000000000",
            ),
            (
                "https://x.com/i/web/status/1800000000000000000/mediaViewer",
                "https://x.com/i/status/1800000000000000000",
                "https://vidleaf.app/i/status/1800000000000000000",
            ),
            (
                "https://x.com/statuses/1800000000000000000/mediaViewer",
                "https://x.com/i/status/1800000000000000000",
                "https://vidleaf.app/i/status/1800000000000000000",
            ),
        ):
            self.assertEqual(detect_platform(raw_x), "x", raw_x)
            self.assertEqual(extract_video_url(raw_x), expected_x, raw_x)
            built_x = build_open_url(raw_x)
            self.assertEqual(built_x["extracted_url"], expected_x)
            self.assertEqual(built_x["domain_swap_url"], expected_swap)
        for non_video_x in (
            "https://x.com/OpenAI/status/1800000000000000000/photo/1",
            "https://x.com/i/spaces/1YqKDqAbCdEf",
            "https://x.com/i/broadcasts/1YqKDqAbCdEf",
            "https://x.com/i/events/1234567890",
            "https://x.com/home/status/1800000000000000000",
        ):
            self.assertEqual(detect_platform(non_video_x), "unknown", non_video_x)

        # P1-4: TikTok / TikTok Lite app-promo filtering (#1284)
        for promo in (
            "https://www.tiktok.com/tiktoklite",
            "https://www.tiktok.com/TikTokLite/",
            "https://m.tiktok.com/download",
            "https://tiktok.com/download/",
            "www.tiktok.com/tiktoklite",
        ):
            self.assertTrue(is_tiktok_app_promo_url(promo), promo)
            if promo.startswith("http"):
                self.assertEqual(detect_platform(promo), "unknown", promo)
        self.assertFalse(is_tiktok_app_promo_url("https://www.tiktok.com/@creator/video/7300000000000000001"))
        self.assertFalse(is_tiktok_app_promo_url("https://vm.tiktok.com/ZMabcdefg/"))
        for non_video_tt in (
            "https://www.tiktok.com/@creator/photo/7300000000000000001",
            "https://www.tiktok.com/@creator/live",
            "https://www.tiktok.com/music/Original-Sound-7300000000000000001",
        ):
            self.assertEqual(detect_platform(non_video_tt), "unknown", non_video_tt)
        self.assertEqual(
            extract_video_url("Download TikTok Lite https://www.tiktok.com/tiktoklite Watch https://vm.tiktok.com/ZMabcdefg/"),
            "https://vm.tiktok.com/ZMabcdefg/",
        )
        self.assertEqual(
            extract_video_url("Get app https://m.tiktok.com/download/ https://www.tiktok.com/@creator/video/7300000000000000001"),
            "https://www.tiktok.com/@creator/video/7300000000000000001",
        )
        self.assertEqual(
            extract_video_url("TikTok Lite https://www.tiktok.com/tiktoklite vm.tiktok.com/ZMabcdefg/"),
            "https://vm.tiktok.com/ZMabcdefg/",
        )

        # P1-5: Strict BV1[0-9A-Za-z]{9} enforcement (#1307, #1313)
        for non_bv1 in ("BV2026ABCDEF", "BVgFSbz6EAhr", "订单号BV2026ABCDEF请查收", "bilibili://video/BV2026ABCDEF"):
            with self.assertRaises(ValueError, msg=non_bv1):
                extract_video_url(non_bv1)
        self.assertEqual(
            extract_video_url("编号BV2026ABCDEF 课程BV1GJ411x7h7?p=2"),
            "https://www.bilibili.com/video/BV1GJ411x7h7?p=2",
        )

        # P2-1: Symmetric vidleaf.app & getvidleaf.com SELF_HOSTS unwrapping (#1250, #1252)
        self.assertEqual(
            SELF_HOSTS,
            frozenset(("vidleaf.app", "www.vidleaf.app", "m.vidleaf.app", "getvidleaf.com", "www.getvidleaf.com", "m.getvidleaf.com")),
        )
        self.assertEqual(detect_platform("https://getvidleaf.com/feed.xml"), "unknown")
        self.assertEqual(
            detect_platform(f"https://link.zhihu.com/?target={quote('https://getvidleaf.com/watch?v=UF8uR6Z6KLc', safe='')}"),
            "unknown",
        )
        self_cases = (
            ("https://vidleaf.app/open?url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DUF8uR6Z6KLc&goal=summary", "youtube", "https://www.youtube.com/watch?v=UF8uR6Z6KLc"),
            ("https://getvidleaf.com/open?url=https%3A%2F%2Fwww.bilibili.com%2Fvideo%2FBV1GJ411x7h7%3Fp%3D3&locale=zh", "bilibili", "https://www.bilibili.com/video/BV1GJ411x7h7?p=3"),
            ("getvidleaf.com/open?url=https%3A%2F%2Fjingxuan.douyin.com%2Fm%2Fvideo%2F7382910485738291048", "douyin", "https://www.douyin.com/video/7382910485738291048"),
            ("https://www.getvidleaf.com/#/v/youtube_UF8uR6Z6KLc", "youtube", "https://www.youtube.com/watch?v=UF8uR6Z6KLc"),
            ("https://m.vidleaf.app/zh/#/v/bilibili_BV1GJ411x7h7_p4", "bilibili", "https://www.bilibili.com/video/BV1GJ411x7h7?p=4"),
            ("getvidleaf.com/#/v/bilibili_ep823456", "bilibili", "https://www.bilibili.com/bangumi/play/ep823456"),
            ("https://vidleaf.app/#/v/biliintl_2049123456", "bilibili", "https://www.bilibili.tv/en/video/2049123456"),
            ("https://getvidleaf.com/#/v/douyin_7380000000000000001", "douyin", "https://www.douyin.com/video/7380000000000000001"),
            ("https://getvidleaf.com/#/v/xiaohongshu_6655443322110099887766AA", "xiaohongshu", "https://www.xiaohongshu.com/explore/6655443322110099887766aa"),
            ("https://vidleaf.app/#/v/tiktok_7300000000000000001", "tiktok", "https://www.tiktok.com/@_/video/7300000000000000001"),
            ("https://getvidleaf.com/#/v/vimeo_76979871", "vimeo", "https://vimeo.com/76979871"),
            ("https://vidleaf.app/#/v/facebook_10156049485672318", "facebook", "https://www.facebook.com/watch/?v=10156049485672318"),
            ("https://getvidleaf.com/#/v/x_1800000000000000000_p2", "x", "https://x.com/i/status/1800000000000000000/video/2"),
            ("https://vidleaf.app/#/v/xiaoyuzhou_65A1B2C3D4E5F60718293A4B", "xiaoyuzhou", "https://www.xiaoyuzhoufm.com/episode/65a1b2c3d4e5f60718293a4b"),
            ("https://getvidleaf.com/#/v/ximalaya_956291436", "ximalaya", "https://www.ximalaya.com/sound/956291436"),
            ("https://vidleaf.app/#/v/applepodcasts_1545953110_1000654321000", "applepodcasts", "https://podcasts.apple.com/us/podcast/id1545953110?i=1000654321000"),
            ("https://getvidleaf.com/#/v/toutiao_7380000000000000001", "toutiao", "https://www.toutiao.com/video/7380000000000000001/"),
            ("https://getvidleaf.com/watch?v=UF8uR6Z6KLc", "youtube", "https://www.youtube.com/watch?v=UF8uR6Z6KLc"),
            ("https://vidleaf.app/watch?v=10156049485672318", "facebook", "https://www.facebook.com/watch/?v=10156049485672318"),
            ("https://getvidleaf.com/en/shorts/UF8uR6Z6KLc", "youtube", "https://www.youtube.com/shorts/UF8uR6Z6KLc"),
            ("www.getvidleaf.com/video/BV1GJ411x7h7?p=2", "bilibili", "https://www.bilibili.com/video/BV1GJ411x7h7?p=2"),
            ("https://getvidleaf.com/bangumi/play/ss45678", "bilibili", "https://www.bilibili.com/bangumi/play/ss45678"),
            ("https://m.getvidleaf.com/video/7380000000000000001", "douyin", "https://www.douyin.com/video/7380000000000000001"),
            ("https://getvidleaf.com/OpenAI/status/1800000000000000000", "x", "https://x.com/i/status/1800000000000000000"),
            ("https://vidleaf.app/en/transcripts/stanford-commencement-UF8uR6Z6KLc", "youtube", "https://www.youtube.com/watch?v=UF8uR6Z6KLc"),
            ("https://getvidleaf.com/es/transcripts/stanford-commencement-UF8uR6Z6KLc/", "youtube", "https://www.youtube.com/watch?v=UF8uR6Z6KLc"),
            ("getvidleaf.com/search/大模型?modal_id=7380000000000000001看一看", "douyin", "https://www.douyin.com/video/7380000000000000001"),
        )
        for raw_self, exp_plat, exp_url in self_cases:
            self.assertEqual(extract_video_url(raw_self), exp_url, raw_self)
            if raw_self.startswith("http"):
                self.assertEqual(detect_platform(raw_self), exp_plat, raw_self)
        for bad_self in (
            "https://vidleaf.app/open?url=https%3A%2F%2Fgetvidleaf.com%2Fwatch%3Fv%3DUF8uR6Z6KLc",
            "https://getvidleaf.com/open?url=https%3A%2F%2Fvidleaf.app%2Fopen%3Furl%3Dhttps%253A%252F%252Fyoutu.be%252FUF8uR6Z6KLc",
            "https://getvidleaf.com/en/youtube-transcript",
        ):
            self.assertEqual(detect_platform(bad_self), "unknown", bad_self)

    def test_v160_six_url_rules_and_timestamped_reader_links(self) -> None:
        # Rule 1: *.cctv.cn support & articctvcn_ self-link unwrapping
        for cctv_cn in (
            "https://tv.cctv.cn/2026/12/01/VIDE1234567890123456.shtml",
            "https://news.cctv.cn/2026/12/01/ARTI1234567890123456.shtml",
            "https://app.cctv.cn/special/m/livevod/index.html?guid=0123456789abcdef0123456789abcdef",
            "news.cctv.cn/2026/12/01/ARTI1234567890123456.shtml",
            "https://news. cctv.cn/2026/12/01/ARTI1234567890123456.shtml",
        ):
            ext = extract_video_url(cctv_cn)
            self.assertEqual(detect_platform(ext), "cctv", cctv_cn)
        self.assertEqual(detect_platform("https://tv.cctv.cn/feed.xml"), "unknown")
        self.assertEqual(
            extract_video_url("https://vidleaf.app/#/v/cctv_articctvcn_news_20261201_ARTI1234567890123456"),
            "https://news.cctv.cn/2026/12/01/ARTI1234567890123456.shtml",
        )
        self.assertEqual(
            detect_platform("https://getvidleaf.com/#/v/cctv_articctvcn_news_20261201_ARTI1234567890123456"),
            "cctv",
        )

        # Rule 2: Ximalaya mobile track & share URLs + mixed-case category slugs
        xm_target = "https://www.ximalaya.com/sound/956291436"
        for xm_raw in (
            "https://m.ximalaya.com/m-revision/common/track/956291436",
            "https://m.ximalaya.com/m-revision/page/track/v2/956291436/",
            "https://m.ximalaya.com/mobile-playpage/track/956291436/1735000000",
            "https://m.ximalaya.com/mobile/v1/track/share/content?trackId=956291436&tpName=weixin",
            "https://m.ximalaya.com/m-revision/page/track/v3?trackId=956291436",
            "https://www.ximalaya.com/revision/track?trackId=956291436",
            "https://www.ximalaya.com/3D_audio/116203711/956291436",
            "https://www.ximalaya.com/NYingShi/116203711/956291436/",
        ):
            self.assertEqual(detect_platform(xm_raw), "ximalaya", xm_raw)
            self.assertEqual(extract_video_url(xm_raw), xm_target, xm_raw)
        for xm_bad in (
            "https://m.ximalaya.com/mobile-playpage/track/956291436/../evil",
            "https://www.ximalaya.com/revision/track?trackId=0",
            "https://www.ximalaya.com/revision/track?trackId=123&trackId=456",
            "https://www.ximalaya.com/Gatekeeper/116203711/956291436",
            "https://www.ximalaya.com/Page/116203711/956291436",
            "https://www.ximalaya.com/Common/116203711/956291436",
            "https://www.ximalaya.com/12345/116203711/956291436",
        ):
            self.assertEqual(detect_platform(xm_bad), "unknown", xm_bad)

        # Rule 3: Xiaohongshu / RedNote locale-prefixed paths
        nid = "691ac1770000000004020b58"
        uid = "5f1111110000000001001111"
        for xhs_u in (
            f"https://www.rednote.com/zh/discovery/item/{nid}?xsec_token=tok_123",
            f"https://www.xiaohongshu.com/en/explore/{nid}",
            f"https://www.rednote.com/zh-TW/user/profile/{uid}/{nid}",
            f"https://m.rednote.com/zh-Hant-HK/discovery/item/{nid.upper()}/",
        ):
            self.assertEqual(detect_platform(xhs_u), "xiaohongshu", xhs_u)
            self.assertEqual(extract_video_url(xhs_u), xhs_u, xhs_u)
        self.assertEqual(
            extract_video_url(f"https://vidleaf.app/zh-Hant-HK/discovery/item/{nid.upper()}"),
            f"https://www.xiaohongshu.com/explore/{nid}",
        )
        for xhs_bad in (
            "https://www.rednote.com/zh/search_result?keyword=podcast",
            "https://www.rednote.com/zh",
            "https://www.xiaohongshu.com/en/explore/not24hex",
        ):
            self.assertEqual(detect_platform(xhs_bad), "unknown", xhs_bad)

        # Rule 4: Short-link glued encoded-space / NBSP / ideographic-space tail stripping
        for raw_short, exp_short, exp_plat in (
            ("https://vt.tiktok.com/ZStNknuVH/%C2%A0%20%E0%B8%96%E0%B9%89%E0%B8%B2", "https://vt.tiktok.com/ZStNknuVH", "tiktok"),
            ("https://vm.tiktok.com/ZMh123abc%C2%A0caption", "https://vm.tiktok.com/ZMh123abc", "tiktok"),
            ("https://v.douyin.com/iY8own_1/%C2%A0%20share-text", "https://v.douyin.com/iY8own_1", "douyin"),
            ("https://b23.tv/AbCdEf1/%20%E3%80%90video%E3%80%91", "https://b23.tv/AbCdEf1", "bilibili"),
            ("https://bili2233.cn/XyZ987/%E3%80%80share", "https://bili2233.cn/XyZ987", "bilibili"),
            ("https://bili.im/IntL12/%09caption", "https://bili.im/IntL12", "bilibili"),
            ("https://xhslink.com/a/1234AbCd/%C2%A0%20note", "https://xhslink.com/a/1234AbCd", "xiaohongshu"),
            ("https://www.rednote.com/o/2abcXYZ/%20rednote", "https://r.rednote.com/o/2abcXYZ", "xiaohongshu"),
            ("https://fb.watch/xYz_123/%C2%A0%20reel", "https://fb.watch/xYz_123", "facebook"),
            ("https://t.co/AbCd1234/%0Apost", "https://t.co/AbCd1234", "x"),
            ("https://xima.tv/XmLy99/%20podcast", "https://xima.tv/XmLy99", "ximalaya"),
            ("https://v.ixigua.com/iYAbCdEf/%E3%80%80西瓜", "https://v.ixigua.com/iYAbCdEf", "toutiao"),
        ):
            self.assertEqual(extract_video_url(raw_short), exp_short, raw_short)
            self.assertEqual(detect_platform(extract_video_url(raw_short)), exp_plat, raw_short)
        self.assertEqual(
            detect_platform("https://vt.tiktok.com/ZStNknuVH/%C2%A0https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DdQw4w9WgXcQ"),
            "unknown",
        )

        # Rule 5: Bilibili wrapper domain unwrapping & glued BV1...https://... split
        for wrap_raw, wrap_exp in (
            ("https://bilibilivideosdownloader.com/BV19E411D78Q", "https://www.bilibili.com/video/BV19E411D78Q"),
            ("https://www.bilibilivideosdownloader.com/video/BV19E411D78Q?p=3", "https://www.bilibili.com/video/BV19E411D78Q?p=3"),
            ("https://bilibilivideosdownloader.com/?url=https%3A%2F%2Fwww.bilibili.com%2Fvideo%2FBV19E411D78Q%3Fp%3D2", "https://www.bilibili.com/video/BV19E411D78Q?p=2"),
            ("https://downsub.com/?url=BV19E411D78Q&p=4", "https://www.bilibili.com/video/BV19E411D78Q?p=4"),
            ("savesubs.com/video/BV19E411D78Q?p=2", "https://www.bilibili.com/video/BV19E411D78Q?p=2"),
            ("BV1dvNazjELqhttps://b23.tv/ueqBWEe", "https://www.bilibili.com/video/BV1dvNazjELq"),
            ("看下BV1dvNazjELqhttps://www.youtube.com/watch?v=dQw4w9WgXcQ", "https://www.bilibili.com/video/BV1dvNazjELq"),
        ):
            self.assertEqual(extract_video_url(wrap_raw), wrap_exp, wrap_raw)
            self.assertEqual(detect_platform(extract_video_url(wrap_raw)), "bilibili", wrap_raw)
        for wrap_bad in (
            "https://bilibilivideosdownloader.com/",
            "https://bilibilivideosdownloader.com/feed.xml",
            "https://bilibilivideosdownloader.com/video/BV19E411D78Q?p=1001",
            "https://downsub.com/?url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DdQw4w9WgXcQ",
        ):
            self.assertEqual(detect_platform(wrap_bad), "unknown", wrap_bad)

        # Rule 6: Reject Bilibili dynamic/text posts unless valid bvid= is present
        for dyn_u in (
            "https://t.bilibili.com/987654321012345678",
            "https://t.vidleaf.app/987654321012345678",
            "https://t.getvidleaf.com/987654321012345678",
            "https://www.bilibili.com/opus/987654321012345678",
            "https://m.bilibili.com/dynamic/987654321012345678",
            "https://www.bilibili.com/v/opus/987654321012345678",
            "https://m.bilibili.com/h5/dynamic/detail/987654321012345678",
            "https://www.bilibili.com/en/opus/987654321012345678?not_bvid=BV1GJ411x7h7",
        ):
            self.assertEqual(detect_platform(dyn_u), "unknown", dyn_u)
        self.assertEqual(
            detect_platform("https://www.bilibili.com/opus/987654321012345678?bvid=BV1GJ411x7h7"),
            "bilibili",
        )
        self.assertEqual(
            extract_video_url("动态 https://t.bilibili.com/987654321012345678 视频 https://www.bilibili.com/video/BV1GJ411x7h7"),
            "https://www.bilibili.com/video/BV1GJ411x7h7",
        )

        # Timestamp preservation in build_open_url
        yt_hms = build_open_url("https://www.youtube.com/watch?v=UF8uR6Z6KLc&t=1m30s")
        self.assertEqual(yt_hms["extracted_url"], "https://www.youtube.com/watch?v=UF8uR6Z6KLc&t=90")
        self.assertEqual(yt_hms["domain_swap_url"], "https://vidleaf.app/watch?v=UF8uR6Z6KLc&t=90")

        yt_start = build_open_url("https://www.youtube.com/watch?v=UF8uR6Z6KLc&start=95.8")
        self.assertEqual(yt_start["extracted_url"], "https://www.youtube.com/watch?v=UF8uR6Z6KLc&t=95")
        self.assertEqual(yt_start["domain_swap_url"], "https://vidleaf.app/watch?v=UF8uR6Z6KLc&t=95")

        yt_short_t = build_open_url("https://youtu.be/UF8uR6Z6KLc?t=90s")
        self.assertEqual(yt_short_t["extracted_url"], "https://youtu.be/UF8uR6Z6KLc?t=90")
        self.assertEqual(yt_short_t["domain_swap_url"], "https://vidleaf.app/watch?v=UF8uR6Z6KLc&t=90")

        bili_hash_t = build_open_url("https://www.bilibili.com/video/BV1GJ411x7h7?p=2#t=1h2m3s")
        self.assertEqual(bili_hash_t["extracted_url"], "https://www.bilibili.com/video/BV1GJ411x7h7?p=2&t=3723")
        self.assertEqual(bili_hash_t["domain_swap_url"], "https://vidleaf.app/video/BV1GJ411x7h7?p=2&t=3723")

        # Timestamped reader_jump_url in search_transcript across locales
        fc = FakeClient(tracks_present=True)
        sr_default = fc.search_transcript("BV1GJ411x7h7", ["核心结论"])
        self.assertEqual(
            sr_default["hits"][0]["reader_jump_url"],
            "https://vidleaf.app/#/v/bilibili_BV1GJ411x7h7?lang=zh-CN&t=65",
        )
        self.assertEqual(sr_default["hits"][0]["jump_url"], sr_default["hits"][0]["reader_jump_url"])
        sr_en = fc.search_transcript("BV1GJ411x7h7", ["核心结论"], locale="en")
        self.assertEqual(
            sr_en["hits"][0]["reader_jump_url"],
            "https://vidleaf.app/en/#/v/bilibili_BV1GJ411x7h7?lang=zh-CN&t=65",
        )
        sr_zh = fc.search_transcript("BV1GJ411x7h7", ["核心结论"], locale="zh")
        self.assertEqual(
            sr_zh["hits"][0]["reader_jump_url"],
            "https://vidleaf.app/?ui=zh#/v/bilibili_BV1GJ411x7h7?lang=zh-CN&t=65",
        )

    def test_tdqs_schema_and_version_parity(self) -> None:
        self.assertEqual(__version__, "1.6.0")
        manifest = json.loads((ROOT / "js" / "tools.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["tools"], TOOLS)
        self.assertEqual(manifest["prompts"], PROMPTS)
        self.assertEqual(manifest["resources"], RESOURCES)
        for pkg_file in ("package.json", "manifest.json", "server.json"):
            data = json.loads((ROOT / pkg_file).read_text(encoding="utf-8"))
            self.assertEqual(data["version"], "1.6.0", pkg_file)
        srv_json = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
        self.assertEqual([p["registryType"] for p in srv_json["packages"]], ["pypi", "npm", "mcpb"])
        self.assertEqual(srv_json["packages"][0]["version"], "1.6.0")
        self.assertEqual(srv_json["packages"][1]["version"], "1.6.0")
        self.assertIn("/v1.6.0/vidleaf-mcp.mcpb", srv_json["packages"][2]["identifier"])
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
        self.assertEqual(responses[0]["result"]["serverInfo"]["version"], "1.6.0")
        self.assertEqual(len(responses[1]["result"]["tools"]), 3)
        read_res = responses[2]["result"]["structuredContent"]
        self.assertEqual(read_res["status"], "ok")
        self.assertIn("01:05", read_res["formatted_transcript"])
        self.assertEqual(responses[3]["result"]["structuredContent"]["total_hits"], 1)
        self.assertEqual(
            responses[3]["result"]["structuredContent"]["hits"][0]["reader_jump_url"],
            "https://vidleaf.app/#/v/bilibili_BV1GJ411x7h7?lang=zh-CN&t=65",
        )
        caps = json.loads(responses[4]["result"]["contents"][0]["text"])
        self.assertEqual(len(caps["platforms"]), 14)
        self.assertEqual(
            caps["chrome_extension"],
            "https://chromewebstore.google.com/detail/vidleaf-video-reader/hodadogncffpjilbkdaghpaoafmklfdc",
        )

        srv_nocap = McpStdioServer(client=FakeClient(tracks_present=False))
        r_nocap = srv_nocap.handle_message(
            {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "read_video_transcript", "arguments": {"url": "BV1GJ411x7h7"}}}
        )
        assert r_nocap is not None
        self.assertEqual(r_nocap["result"]["structuredContent"]["status"], "asr_confirmation_required")
        self.assertIn("https://vidleaf.app/open?url=", r_nocap["result"]["structuredContent"]["open_url"])


if __name__ == "__main__":
    unittest.main()
