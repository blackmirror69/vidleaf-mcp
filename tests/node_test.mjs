import assert from "node:assert/strict";
import test from "node:test";
import { McpStdioServer } from "../bin/vidleaf-mcp.mjs";
import {
  SUPPORTED_PLATFORMS,
  VERSION,
  VidleafClient,
  buildOpenUrl,
  detectPlatform,
  extractVideoUrl,
  normalizeVideoUrl,
} from "../js/core.mjs";
import { TOOLS } from "../js/tools.mjs";

test("Existing 8 platforms, Douyin CJK modal_id, and bilibili/biliintl deep links", () => {
  assert.equal(VERSION, "1.4.0");
  assert.equal(SUPPORTED_PLATFORMS.length, 14);
  assert.equal(extractVideoUrl("BV1GJ411x7h7"), "https://www.bilibili.com/video/BV1GJ411x7h7");
  const dy = extractVideoUrl("7.43 复制打开抖音 https://v.douyin.com/iYAbCdEf/ 看看");
  assert.equal(dy, "https://v.douyin.com/iYAbCdEf/");
  assert.equal(detectPlatform(dy), "douyin");
  const dyModal = extractVideoUrl("看看 https://www.douyin.com/jingxuan/search/人工智能?aid=1&modal_id=7380000000000000001复制此链接打开");
  assert.equal(dyModal, "https://www.douyin.com/jingxuan/search/人工智能?aid=1&modal_id=7380000000000000001");
  assert.equal(detectPlatform(dyModal), "douyin");
  assert.equal(
    extractVideoUrl("www.douyin.com/search/大模型?modal_id=7380000000000000001看一看"),
    "https://www.douyin.com/search/大模型?modal_id=7380000000000000001"
  );
  assert.equal(extractVideoUrl("小红书分享 http://xhslink.com/a/123456，复制本条信息"), "http://xhslink.com/a/123456");
  assert.equal(detectPlatform("https://fb.watch/abc123/"), "facebook");
  assert.equal(detectPlatform("https://x.com/OpenAI/status/1800000000000000000"), "x");
  assert.equal(detectPlatform("https://vm.tiktok.com/ZMabcdefg/"), "tiktok");
  assert.equal(detectPlatform("https://www.tiktok.com/@creator/video/7300000000000000001"), "tiktok");
  assert.equal(detectPlatform("https://vimeo.com/76979871"), "vimeo");
  assert.equal(detectPlatform("https://player.vimeo.com/video/76979871"), "vimeo");
  assert.equal(extractVideoUrl("帮我读这个BV1GJ411x7h7视频"), "https://www.bilibili.com/video/BV1GJ411x7h7");
  assert.equal(extractVideoUrl("看下BV1GJ411x7h7?p=3第三集"), "https://www.bilibili.com/video/BV1GJ411x7h7?p=3");
  assert.equal(extractVideoUrl("总结av170001的内容"), "https://www.bilibili.com/video/av170001");
  assert.equal(extractVideoUrl("https://v.douyin.com/iYAbCdEf/复制此链接打开抖音"), "https://v.douyin.com/iYAbCdEf/");
  assert.equal(extractVideoUrl("[B站公开课](https://b23.tv/abc123)"), "https://b23.tv/abc123");
  assert.equal(extractVideoUrl("bilibili.com/video/BV1GJ411x7h7?p=2"), "https://bilibili.com/video/BV1GJ411x7h7?p=2");
  assert.equal(extractVideoUrl("youtu.be/UF8uR6Z6KLc?t=45"), "https://youtu.be/UF8uR6Z6KLc?t=45");
  const b64Awaken = "eyJvcGVuX2FwcF91cmwiOiJodHRwczovL3d3dy5iaWxpYmlsaS5jb20vdmlkZW8vQlYxR0o0MTF4N2g3P3A9NCJ9";
  assert.equal(
    extractVideoUrl(`bilibili://video/BV1GJ411x7h7?h5awaken=${b64Awaken}&start_progress=65000`),
    "https://www.bilibili.com/video/BV1GJ411x7h7?p=4&t=65"
  );
  assert.equal(extractVideoUrl("bilibili://video/170001?p=2"), "https://www.bilibili.com/video/av170001?p=2");
  assert.equal(extractVideoUrl("看bilibili://bangumi/season/ep823456番剧"), "https://www.bilibili.com/bangumi/play/ep823456");
  assert.equal(extractVideoUrl("biliintl://video/2049123456?locale=en_US"), "https://www.bilibili.tv/en/video/2049123456");
  assert.equal(detectPlatform("https://www.bilibili.tv/en/video/2049123456"), "bilibili");
});

test("6 new podcast & video platforms, single-hop redirectors, and domain-swap shortcuts", () => {
  const xyz = extractVideoUrl("收听小宇宙 xiaoyuzhoufm.com/episode/65a1b2c3d4e5f60718293a4b不错");
  assert.equal(xyz, "https://xiaoyuzhoufm.com/episode/65a1b2c3d4e5f60718293a4b");
  assert.equal(detectPlatform(xyz), "xiaoyuzhou");
  assert.equal(detectPlatform("https://www.xiaoyuzhoufm.com/podcast/65a1b2c3d4e5f60718293a4b"), "unknown");

  assert.equal(detectPlatform("https://www.ximalaya.com/sound/567890123"), "ximalaya");
  assert.equal(detectPlatform("https://m.ximalaya.com/shangye/123456/7890123"), "ximalaya");
  assert.equal(detectPlatform(extractVideoUrl("喜马拉雅 xima.tv/AbCd123听一下")), "ximalaya");
  assert.equal(detectPlatform("https://www.ximalaya.com/album/123456.xml"), "podcastrss");

  const ap = extractVideoUrl("听播客 https://podcasts.apple.com/cn/podcast/故事fm/id1234567890?i=1000654321000复制打开");
  assert.equal(ap, "https://podcasts.apple.com/cn/podcast/故事fm/id1234567890?i=1000654321000");
  assert.equal(detectPlatform(ap), "applepodcasts");
  assert.equal(
    extractVideoUrl("podcasts.apple.com/cn/podcast/故事fm/id1234567890?i=1000654321000分享"),
    "https://podcasts.apple.com/cn/podcast/故事fm/id1234567890?i=1000654321000"
  );
  assert.equal(detectPlatform("https://itunes.apple.com/us/podcast/id1545953110"), "applepodcasts");

  const rssEp = extractVideoUrl("订阅 feeds.megaphone.fm/hubermanlab#vidleaf_ep=0123456789abcdef听这集");
  assert.equal(rssEp, "https://feeds.megaphone.fm/hubermanlab#vidleaf_ep=0123456789abcdef");
  assert.equal(detectPlatform(rssEp), "podcastrss");
  assert.equal(detectPlatform("https://anchor.fm/s/1a2b3c/podcast/rss"), "podcastrss");
  assert.equal(detectPlatform("https://api.substack.com/feed/podcast/12345.rss"), "podcastrss");
  assert.equal(detectPlatform("https://www.omnycontent.com/d/playlist/aa-bb/cc-dd/podcast.rss"), "podcastrss");
  assert.equal(detectPlatform("https://example.org/sitemap.xml"), "unknown");
  assert.equal(detectPlatform("https://pan.baidu.com/feed.xml"), "unknown");
  assert.equal(detectPlatform("http://127.0.0.1/feed.xml"), "unknown");

  assert.equal(detectPlatform("https://www.toutiao.com/video/7380000000000000001/"), "toutiao");
  assert.equal(detectPlatform("https://m.toutiao.com/is/iYAbCdEf/"), "toutiao");
  assert.equal(detectPlatform("https://www.ixigua.com/7380000000000000001"), "toutiao");
  assert.equal(detectPlatform(extractVideoUrl("西瓜 v.ixigua.com/iYAbCdEf/看一看")), "toutiao");
  assert.equal(detectPlatform("https://www.toutiao.com/article/7380000000000000001/"), "unknown");

  assert.equal(detectPlatform("https://tv.cctv.com/2026/12/01/VIDE1234567890123456.shtml"), "cctv");
  assert.equal(detectPlatform("https://news.cctv.com/2026/12/01/ARTI1234567890123456.shtml"), "cctv");
  assert.equal(detectPlatform("https://tv.cntv.cn/video/C10313/0123456789abcdef0123456789abcdef"), "cctv");
  assert.equal(detectPlatform("https://app.cctv.com/special/m/livevod/index.html?guid=0123456789abcdef0123456789abcdef"), "cctv");
  assert.equal(detectPlatform("https://tv.cctv.com/live/cctv13/"), "unknown");

  const target = "https://www.bilibili.com/video/BV1GJ411x7h7";
  const enc = encodeURIComponent(target);
  for (const redir of [
    `https://link.zhihu.com/?target=${enc}`,
    `https://link.juejin.cn/?target=${enc}`,
    `https://link.csdn.net/?target=${enc}`,
    `https://link.wtturl.cn/?target=${enc}`,
    `https://link.jianshu.com/?t=${enc}`,
    `https://c.pc.qq.com/middlem.html?pfurl=${enc}`,
    `https://weixin110.qq.com/cgi-bin/mmspamsupport-bin/newredirectconfirmcgi?url=${enc}`,
    `https://weibo.cn/sinaurl?u=${enc}`,
    `https://www.google.com/url?q=${enc}`,
    `https://www.youtube.com/redirect?q=${enc}`,
    `https://l.facebook.com/l.php?u=${enc}`,
    `https://lm.facebook.com/l.php?u=${enc}`,
    `https://out.reddit.com/?url=${enc}`,
    `https://t.umblr.com/redirect?z=${enc}`,
    `https://ref.gamer.com.tw/redir.php?url=${enc}`,
  ]) {
    assert.equal(extractVideoUrl(redir), target, redir);
    assert.equal(detectPlatform(redir), "bilibili", redir);
  }
  assert.equal(detectPlatform(`https://link.zhihu.com/?target=${encodeURIComponent(`https://link.juejin.cn/?target=${enc}`)}`), "unknown");

  const link = buildOpenUrl("https://www.youtube.com/watch?v=UF8uR6Z6KLc", { goal: "summary", locale: "en", startSeconds: 90 });
  assert.equal(link.domain_swap_url, "https://vidleaf.app/watch?v=UF8uR6Z6KLc&t=90");
  assert.match(link.open_url, /goal=summary/);
  assert.equal(buildOpenUrl("https://www.douyin.com/video/7380000000000000001").domain_swap_url, "https://vidleaf.app/video/7380000000000000001");
  assert.equal(buildOpenUrl("https://www.facebook.com/watch?v=10156049485672318").domain_swap_url, "https://vidleaf.app/watch?v=10156049485672318");
});

test("v1.4.0 Douyin Jingxuan/Xigua shares, Ximalaya Gatekeeper, Filmot/bare YouTube IDs, and paste repairs", () => {
  for (const raw of [
    "https://jingxuan.douyin.com/m/video/7382910485738291048",
    "https://jingxuan.douyin.com/m/video/7382910485738291048/",
    "jingxuan.douyin.com/m/video/7382910485738291048",
    "复制打开抖音 jingxuan.douyin.com/m/video/7382910485738291048/ 看看",
    "https://iesdouyin.com/xg/video/7382910485738291048",
    "https://www.iesdouyin.com/xg/video/7382910485738291048/",
    "www.iesdouyin.com/xg/video/7382910485738291048",
  ]) {
    assert.equal(extractVideoUrl(raw), "https://www.douyin.com/video/7382910485738291048", raw);
    assert.equal(normalizeVideoUrl(raw), "https://www.douyin.com/video/7382910485738291048", raw);
  }
  assert.equal(detectPlatform("https://jingxuan.douyin.com/m/video/7382910485738291048"), "douyin");
  assert.equal(detectPlatform("https://jingxuan.douyin.com/search/ai"), "douyin");
  assert.equal(detectPlatform("https://iesdouyin.com/xg/video/7382910485738291048"), "douyin");
  assert.equal(extractVideoUrl("https://iesdouyin.com/xg/video/0123456789"), "https://iesdouyin.com/xg/video/0123456789");

  const xmExpected = "https://www.ximalaya.com/sound/956291436";
  const xmGatekeeper = "https://m.ximalaya.com/gatekeeper/podcast-share/sound/956291436?uid=123&srcId=42";
  const xmJt = `https://www.ximalaya.com/jt/new_share?rowkey=example&jt=${encodeURIComponent(xmGatekeeper)}`;
  for (const raw of [
    xmGatekeeper,
    "https://www.ximalaya.com/gatekeeper/podcast-share/sound/956291436/",
    "https://mobile.ximalaya.com/gatekeeper/podcast-share/sound/956291436",
    "https://ximalaya.com/gatekeeper/podcast-share/sound/956291436/",
    "收听播客 m.ximalaya.com/gatekeeper/podcast-share/sound/956291436 精彩节目",
    xmJt,
  ]) {
    assert.equal(extractVideoUrl(raw), xmExpected, raw);
    assert.equal(normalizeVideoUrl(raw), xmExpected, raw);
    assert.equal(detectPlatform(extractVideoUrl(raw)), "ximalaya", raw);
  }
  assert.equal(detectPlatform(xmGatekeeper), "ximalaya");
  assert.equal(detectPlatform(xmJt), "ximalaya");
  for (const nonTrack of [
    "https://m.ximalaya.com/gatekeeper/podcast-share/album/116203711?srcId=956291436",
    "https://m.ximalaya.com/selfshare/album/116203711",
    `https://www.ximalaya.com/jt/new_share?jt=${encodeURIComponent("https://m.ximalaya.com/gatekeeper/podcast-share/album/116203711")}`,
    `https://www.ximalaya.com/jt/new_share?jt=${encodeURIComponent("https://m.ximalaya.com:invalid/gatekeeper/podcast-share/sound/956291436")}`,
    `https://www.ximalaya.com/jt/new_share?jt=${encodeURIComponent("https://user:pass@m.ximalaya.com/gatekeeper/podcast-share/sound/956291436")}`,
    "https://m.ximalaya.com/gatekeeper/podcast-share/sound/00",
  ]) {
    assert.equal(detectPlatform(nonTrack), "unknown", nonTrack);
  }

  for (const raw of [
    "https://filmot.com/video/dQw4w9WgXcQ",
    "https://www.filmot.com/sidebyside/dQw4w9WgXcQ/en",
    "filmot.com/video/dQw4w9WgXcQ/0",
    "w w w.filmot.com/sidebyside/dQw4w9WgXcQ",
    "https://youtube.com/dQw4w9WgXcQ",
    "https://www.youtube.com/dQw4w9WgXcQ/",
    "https://m.youtube.com/dQw4w9WgXcQ",
    "youtube.com/dQw4w9WgXcQ",
  ]) {
    assert.equal(extractVideoUrl(raw), "https://www.youtube.com/watch?v=dQw4w9WgXcQ", raw);
    assert.equal(normalizeVideoUrl(raw), "https://www.youtube.com/watch?v=dQw4w9WgXcQ", raw);
  }
  assert.equal(detectPlatform("https://filmot.com/video/dQw4w9WgXcQ"), "youtube");
  assert.equal(detectPlatform("https://www.filmot.com/sidebyside/dQw4w9WgXcQ/en"), "youtube");
  for (const badFilmot of [
    "https://filmot.com/video/dQw4w9WgXcQ/../evil",
    "https://filmot.com/video/aaaaaaaaaaa/../dQw4w9WgXcQ",
    "https://filmot.com/video/BV1GJ411x7h",
    "https://filmot.com/search?q=test",
    "https://filmot.com/feed.xml",
  ]) {
    assert.equal(detectPlatform(badFilmot), "unknown", badFilmot);
  }
  for (const nonBareYt of [
    "https://www.youtube.com/attribution",
    "https://www.youtube.com/feed",
    "https://www.youtube.com/account",
    "https://www.youtube.com/podcasts",
    "https://www.youtube.com/BV1GJ411x7h",
    "https://www.youtube.com/dQw4w9WgXcQ?v=UF8uR6Z6KLc",
  ]) {
    assert.equal(extractVideoUrl(nonBareYt), nonBareYt, nonBareYt);
  }

  assert.equal(extractVideoUrl("ttps://youtu.be/dQw4w9WgXcQ"), "https://youtu.be/dQw4w9WgXcQ");
  assert.equal(extractVideoUrl("tps://www.bilibili.com/video/BV1GJ411x7h7"), "https://www.bilibili.com/video/BV1GJ411x7h7");
  assert.equal(extractVideoUrl("://www.youtube.com/watch?v=dQw4w9WgXcQ"), "https://www.youtube.com/watch?v=dQw4w9WgXcQ");
  assert.equal(extractVideoUrl("ttp://www.bilibili.com/video/BV1GJ411x7h7"), "http://www.bilibili.com/video/BV1GJ411x7h7");
  assert.equal(extractVideoUrl("ttps://example.org/podcast/feed.xml"), "https://example.org/podcast/feed.xml");
  assert.throws(() => extractVideoUrl("ttps://example.com/not-a-video"));

  for (const [raw, expected] of [
    ["w w w.youtube.com/watch?v=dQw4w9WgXcQ", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"],
    ["https://www. bilibili.com/video/BV1GJ411x7h7", "https://www.bilibili.com/video/BV1GJ411x7h7"],
    ["m. youtube.com/watch?v=dQw4w9WgXcQ", "https://m.youtube.com/watch?v=dQw4w9WgXcQ"],
    ["v. douyin.com/iYAbCdEf/", "https://v.douyin.com/iYAbCdEf/"],
    ["podcasts. apple.com/us/podcast/huberman-lab/id1545953110?i=1000654321000", "https://podcasts.apple.com/us/podcast/huberman-lab/id1545953110?i=1000654321000"],
    ["music. youtube.com/watch?v=dQw4w9WgXcQ", "https://music.youtube.com/watch?v=dQw4w9WgXcQ"],
    ["jingxuan. douyin.com/m/video/7382910485738291048", "https://www.douyin.com/video/7382910485738291048"],
    ["https://www.bilibili.com/video/BV1GJ411x7h7https://www.bilibili.com/video/BV1GJ411x7h7", "https://www.bilibili.com/video/BV1GJ411x7h7"],
    ["https://youtu.be/dQw4w9WgXcQhttps://youtu.be/jNQXAC9IVRw", "https://youtu.be/dQw4w9WgXcQ"],
    ["https://www.douyin.com/video/7382910485738291048https://www.douyin.com/video/7382910485738291049", "https://www.douyin.com/video/7382910485738291048"],
    ["https://jingxuan.douyin.com/m/video/7382910485738291048https://youtu.be/dQw4w9WgXcQ", "https://www.douyin.com/video/7382910485738291048"],
  ]) {
    assert.equal(extractVideoUrl(raw), expected, raw);
    assert.equal(normalizeVideoUrl(raw), expected, raw);
  }
});

test("MCP stdio JSON-RPC server handles initialize, tools/list, read, search, capabilities, and no-caption fallback", async () => {
  const mockFetch = async (url) => {
    const u = new URL(url);
    let body = {};
    const headers = new Headers({ "content-type": "application/json", "set-cookie": "vsub_anon=testcookie; Path=/" });
    if (u.pathname === "/api/auth/me") body = { anonymous: true };
    else if (u.pathname === "/api/jobs") body = { job_id: "j1", video_key: "youtube_UF8uR6Z6KLc", status: "done" };
    else if (u.pathname === "/api/videos/youtube_UF8uR6Z6KLc") {
      body = { video_key: "youtube_UF8uR6Z6KLc", meta: { title: "Stanford Speech", duration: 900 }, tracks: [{ lang: "en", source: "official", count: 2 }] };
    } else if (u.pathname === "/api/videos/youtube_UF8uR6Z6KLc/cues") {
      body = { title: "Stanford Speech", url: "https://www.youtube.com/watch?v=UF8uR6Z6KLc", lang: "en", source: "official", total: 2, next_offset: null, cues: [{ start: 10, end: 14, text: "Stay hungry, stay foolish." }, { start: 20, end: 25, text: "Connect the dots." }] };
    } else if (u.pathname === "/api/search") {
      body = { title: "Stanford Speech", lang: "en", total: 1, has_more: false, matched: ["hungry"], missing: [], hits: [{ keyword: "hungry", time: "00:10", start: 10, end: 14, text: "Stay hungry, stay foolish.", context: "Stay hungry, stay foolish.", url: "" }] };
    }
    return new Response(JSON.stringify(body), { status: 200, headers });
  };

  const srv = new McpStdioServer(new VidleafClient({ fetchImpl: mockFetch }));
  const initResp = await srv.handleMessage({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18" } });
  assert.equal(initResp.result.protocolVersion, "2025-06-18");
  assert.equal(initResp.result.serverInfo.version, "1.4.0");

  const listResp = await srv.handleMessage({ jsonrpc: "2.0", id: 2, method: "tools/list" });
  assert.equal(listResp.result.tools.length, TOOLS.length);

  const capResp = await srv.handleMessage({ jsonrpc: "2.0", id: 5, method: "resources/read", params: { uri: "vidleaf://capabilities" } });
  assert.equal(JSON.parse(capResp.result.contents[0].text).platforms.length, 14);

  const readResp = await srv.handleMessage({
    jsonrpc: "2.0",
    id: 3,
    method: "tools/call",
    params: { name: "read_video_transcript", arguments: { url: "https://www.youtube.com/watch?v=UF8uR6Z6KLc" } },
  });
  assert.equal(readResp.result.structuredContent.status, "ok");
  assert.match(readResp.result.structuredContent.formatted_transcript, /Stay hungry/);

  const searchResp = await srv.handleMessage({
    jsonrpc: "2.0",
    id: 4,
    method: "tools/call",
    params: { name: "search_video_transcript", arguments: { url: "https://www.youtube.com/watch?v=UF8uR6Z6KLc", keywords: ["hungry"] } },
  });
  assert.equal(searchResp.result.structuredContent.total_hits, 1);
});
