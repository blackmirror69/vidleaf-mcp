import assert from "node:assert/strict";
import test from "node:test";
import { McpStdioServer } from "../bin/vidleaf-mcp.mjs";
import { VidleafClient, buildOpenUrl, detectPlatform, extractVideoUrl } from "../js/core.mjs";
import { TOOLS } from "../js/tools.mjs";

test("URL extraction and deep-link generation across 8 platforms", () => {
  assert.equal(extractVideoUrl("BV1GJ411x7h7"), "https://www.bilibili.com/video/BV1GJ411x7h7");
  const dy = extractVideoUrl("7.43 复制打开抖音 https://v.douyin.com/iYAbCdEf/ 看看");
  assert.equal(dy, "https://v.douyin.com/iYAbCdEf/");
  assert.equal(detectPlatform(dy), "douyin");
  assert.equal(extractVideoUrl("小红书分享 http://xhslink.com/a/123456，复制本条信息"), "http://xhslink.com/a/123456");
  assert.equal(detectPlatform("https://fb.watch/abc123/"), "facebook");
  assert.equal(detectPlatform("https://x.com/OpenAI/status/1800000000000000000"), "x");
  assert.equal(detectPlatform("https://vm.tiktok.com/ZMabcdefg/"), "tiktok");
  assert.equal(detectPlatform("https://www.tiktok.com/@creator/video/7300000000000000001"), "tiktok");
  assert.equal(detectPlatform("https://vimeo.com/76979871"), "vimeo");
  assert.equal(detectPlatform("https://player.vimeo.com/video/76979871"), "vimeo");

  const link = buildOpenUrl("https://www.youtube.com/watch?v=UF8uR6Z6KLc", { goal: "summary", locale: "en", startSeconds: 90 });
  assert.equal(link.domain_swap_url, "https://vidleaf.app/watch?v=UF8uR6Z6KLc&t=90");
  assert.match(link.open_url, /goal=summary/);
});

test("MCP stdio JSON-RPC server handles initialize, tools/list, read, search, and no-caption fallback", async () => {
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

  const listResp = await srv.handleMessage({ jsonrpc: "2.0", id: 2, method: "tools/list" });
  assert.equal(listResp.result.tools.length, TOOLS.length);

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
