// Zero-dependency Node 18+ URL normalizer & Vidleaf HTTP client.

export const VERSION = "1.2.0";
export const DEFAULT_BASE_URL = "https://vidleaf.app";
export const ALLOWED_LOCALES = ["zh", "zh-Hant", "en", "pt-BR", "ja", "es"];
export const ALLOWED_GOALS = ["transcript", "summary"];
const MAX_SHARE_INPUT = 4096;
const MAX_BILI_DEEP_LINK_INPUT = 8192;

const URL_RE = /https?:\/\/[A-Za-z0-9\-._~:/?#@!$&'*+,;=%]+/gi;
const BILI_DEEP_RE = /bilibili:\/\/video\/(BV[0-9A-Za-z]{10}|av[1-9][0-9]{0,19}|[1-9][0-9]{0,19})(?:[/?#]([A-Za-z0-9\-._~:/?#@!$&'*+,;=%]*))?/i;
const BARE_HOST_URL_RE = /(?<![A-Za-z0-9@:/\\?=#%.-])(?:\/\/)?((?:(?:www|m|mobile|music|player|vm|vt|web|v)\.)?(?:youtube\.com|youtu\.be|youtube-nocookie\.com|bilibili\.com|b23\.tv|bilibili\.tv|biliintl\.com|bili\.im|bili2233\.cn|tiktok\.com|vimeo\.com|douyin\.com|iesdouyin\.com|xiaohongshu\.com|rednote\.com|xhslink\.com|xhslink\.cn|facebook\.com|fb\.watch|fb\.com|x\.com|twitter\.com|t\.co)\/[A-Za-z0-9\-._~:/?#@!$&'*+,;=%]+)/gi;
const BV_RE = /(?<![A-Za-z0-9])(BV[0-9A-Za-z]{10})(?:(?:\/p=|[?&]p=)([1-9][0-9]{0,3}))?(?![A-Za-z0-9])/;
const AV_RE = /(?<![A-Za-z0-9])av([1-9][0-9]{0,19})(?:(?:\/p=|[?&]p=)([1-9][0-9]{0,3}))?(?![0-9])/i;
const TRAILING_PUNCT_RE = /[.,;:!?']+$/;

function parseValidPart(rawP) {
  if (!rawP || !/^[1-9][0-9]{0,3}$/.test(rawP)) return null;
  const n = Number(rawP);
  return n >= 1 && n <= 1000 ? n : null;
}

function extractH5AwakenPart(queryStr) {
  const params = new URLSearchParams(queryStr);
  const vals = params.getAll("h5awaken").filter(Boolean);
  if (vals.length !== 1) return null;
  let raw = vals[0].trim();
  if (raw.includes("%")) {
    try { raw = decodeURIComponent(raw).trim(); } catch { return null; }
  }
  let b64 = raw.replace(/ /g, "+").replace(/-/g, "+").replace(/_/g, "/");
  if (!b64 || b64.length % 4 === 1 || !/^[A-Za-z0-9+/]+={0,2}$/.test(b64)) return null;
  b64 += "=".repeat((4 - (b64.length % 4)) % 4);
  let decoded = "";
  try {
    decoded = Buffer.from(b64, "base64").toString("utf8").trim();
  } catch {
    return null;
  }
  let openUrl = "";
  if (decoded.startsWith("{")) {
    try {
      const obj = JSON.parse(decoded);
      if (obj && typeof obj.open_app_url === "string") openUrl = obj.open_app_url.trim();
    } catch { return null; }
  } else {
    const inner = new URLSearchParams(decoded.replace(/^\?/, ""));
    const openVals = inner.getAll("open_app_url").map((v) => v.trim()).filter(Boolean);
    if (openVals.length === 1) openUrl = openVals[0];
  }
  if (/^https?%3a/i.test(openUrl)) {
    try { openUrl = decodeURIComponent(openUrl).trim(); } catch { return null; }
  }
  if (!openUrl) return null;
  try {
    const u = new URL(openUrl);
    const pVals = u.searchParams.getAll("p");
    return pVals.length === 1 ? parseValidPart(pVals[0]) : null;
  } catch {
    return null;
  }
}

function resolveBiliDeepLink(rawId, tail) {
  const lower = rawId.toLowerCase();
  const vid = lower.startsWith("bv") ? `BV${rawId.slice(2)}` : (lower.startsWith("av") ? `av${rawId.slice(2)}` : `av${rawId}`);
  const queryStr = tail ? tail.split("#", 1)[0].replace(/^[/?]+/, "") : "";
  const params = new URLSearchParams(queryStr);
  const pVals = params.getAll("p").map((v) => v.trim()).filter(Boolean);
  const part = pVals.length === 1 ? parseValidPart(pVals[0]) : extractH5AwakenPart(queryStr);
  const out = [];
  if (part && part > 1) out.push(`p=${part}`);
  const tVal = (params.get("t") || "").trim();
  const spVal = (params.get("start_progress") || "").trim();
  if (/^[0-9]+$/.test(tVal) && Number(tVal) > 0) out.push(`t=${tVal}`);
  else if (/^[0-9]+$/.test(spVal) && Number(spVal) >= 1000) out.push(`t=${Math.floor(Number(spVal) / 1000)}`);
  return `https://www.bilibili.com/video/${vid}${out.length ? `?${out.join("&")}` : ""}`;
}

export function detectPlatform(rawUrl) {
  let host = "";
  try {
    host = new URL(rawUrl).hostname.toLowerCase();
  } catch {
    return "unknown";
  }
  const bare = host.startsWith("www.") || host.startsWith("m.") ? host.slice(host.indexOf(".") + 1) : host;
  if (["youtube.com", "youtu.be", "youtube-nocookie.com"].includes(bare) || host === "music.youtube.com") return "youtube";
  if (["bilibili.com", "b23.tv", "bilibili.tv", "biliintl.com", "bili.im", "bili2233.cn"].includes(bare)) return "bilibili";
  if (bare === "tiktok.com" || ["vm.tiktok.com", "vt.tiktok.com"].includes(host)) return "tiktok";
  if (bare === "vimeo.com" || host === "player.vimeo.com") return "vimeo";
  if (["douyin.com", "iesdouyin.com"].includes(bare) || host === "v.douyin.com") return "douyin";
  if (["xiaohongshu.com", "rednote.com", "xhslink.com", "xhslink.cn"].includes(bare)) return "xiaohongshu";
  if (["facebook.com", "fb.watch"].includes(bare) || ["web.facebook.com", "fb.com"].includes(host)) return "facebook";
  if (["x.com", "twitter.com", "t.co"].includes(bare) || ["mobile.twitter.com", "mobile.x.com"].includes(host)) return "x";
  return "unknown";
}

export function extractVideoUrl(rawInput) {
  const text = String(rawInput || "").trim();
  if (!text) throw new Error("Video URL or share text cannot be empty.");
  const hasBiliDeep = text.toLowerCase().includes("bilibili://video/");
  const limit = hasBiliDeep ? MAX_BILI_DEEP_LINK_INPUT : MAX_SHARE_INPUT;
  if (text.length > limit) throw new Error(`Input exceeds ${limit} characters; pass a single video URL or share snippet.`);

  if (hasBiliDeep) {
    const dm = text.match(BILI_DEEP_RE);
    if (dm) return resolveBiliDeepLink(dm[1], (dm[2] || "").replace(TRAILING_PUNCT_RE, ""));
  }

  const matches = Array.from(text.matchAll(URL_RE), (m) => m[0].replace(TRAILING_PUNCT_RE, ""));
  if (matches.length > 0) {
    const supported = matches.find((u) => detectPlatform(u) !== "unknown");
    return supported || matches[0];
  }
  for (const bm of text.matchAll(BARE_HOST_URL_RE)) {
    const candidate = `https://${bm[1].replace(TRAILING_PUNCT_RE, "")}`;
    if (detectPlatform(candidate) !== "unknown") return candidate;
  }
  const bv = text.match(BV_RE);
  if (bv) {
    const part = parseValidPart(bv[2]);
    return `https://www.bilibili.com/video/${bv[1]}${part && part > 1 ? `?p=${part}` : ""}`;
  }
  const av = text.match(AV_RE);
  if (av) {
    const part = parseValidPart(av[2]);
    return `https://www.bilibili.com/video/av${av[1]}${part && part > 1 ? `?p=${part}` : ""}`;
  }
  throw new Error("No supported video URL found. Provide a link from YouTube, Bilibili, TikTok, Vimeo, Facebook, Douyin, Xiaohongshu, or X.");
}

export function formatTimestamp(seconds) {
  const total = Math.max(0, Math.floor(Number(seconds) || 0));
  const hrs = Math.floor(total / 3600);
  const mins = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  const pad = (n) => String(n).padStart(2, "0");
  return hrs > 0 ? `${pad(hrs)}:${pad(mins)}:${pad(secs)}` : `${pad(mins)}:${pad(secs)}`;
}

export function formatSrtTimestamp(seconds) {
  const msTotal = Math.max(0, Math.round((Number(seconds) || 0) * 1000));
  const hrs = Math.floor(msTotal / 3600000);
  const mins = Math.floor((msTotal % 3600000) / 60000);
  const secs = Math.floor((msTotal % 60000) / 1000);
  const ms = msTotal % 1000;
  const pad = (n, w = 2) => String(n).padStart(w, "0");
  return `${pad(hrs)}:${pad(mins)}:${pad(secs)},${pad(ms, 3)}`;
}

export function buildOpenUrl(rawInput, { goal = "transcript", locale = "", startSeconds = null, baseUrl = DEFAULT_BASE_URL } = {}) {
  if (!ALLOWED_GOALS.includes(goal)) throw new Error(`Invalid goal '${goal}'; expected 'transcript' or 'summary'.`);
  const normLocale = locale === "zh-CN" ? "zh" : (locale || "").trim();
  if (normLocale && !ALLOWED_LOCALES.includes(normLocale)) {
    throw new Error(`Unsupported locale '${locale}'; choose from ${ALLOWED_LOCALES.join(", ")}.`);
  }
  let targetUrl = extractVideoUrl(rawInput);
  const platform = detectPlatform(targetUrl);
  if (startSeconds !== null && startSeconds !== undefined && Number(startSeconds) > 0 && ["youtube", "bilibili"].includes(platform)) {
    const u = new URL(targetUrl);
    u.searchParams.set("t", String(Math.floor(Number(startSeconds))));
    targetUrl = u.toString();
  }
  const root = baseUrl.replace(/\/+$/, "");
  const makeOpen = (g) => {
    const parts = [`url=${encodeURIComponent(targetUrl)}`];
    if (normLocale) parts.push(`locale=${encodeURIComponent(normLocale)}`);
    if (g === "summary") parts.push("goal=summary");
    return `${root}/open?${parts.join("&")}`;
  };
  const openUrl = makeOpen(goal);
  const summaryOpenUrl = makeOpen("summary");
  let domainSwapUrl = null;
  try {
    const u = new URL(targetUrl);
    const h = u.hostname.toLowerCase();
    if (platform === "youtube" && ["www.youtube.com", "youtube.com", "m.youtube.com"].includes(h) &&
        (u.pathname === "/watch" || ["/shorts/", "/live/", "/embed/"].some((p) => u.pathname.startsWith(p)))) {
      domainSwapUrl = `${root}${u.pathname}${u.search}`;
    } else if (platform === "bilibili" && ["www.bilibili.com", "bilibili.com", "m.bilibili.com"].includes(h) &&
        ["/video/", "/bangumi/play/", "/cheese/play/"].some((p) => u.pathname.startsWith(p))) {
      domainSwapUrl = `${root}${u.pathname}${u.search}`;
    } else if (platform === "x" && ["x.com", "www.x.com", "twitter.com", "www.twitter.com"].includes(h) &&
        (u.pathname.includes("/status/") || u.pathname.startsWith("/i/status/"))) {
      domainSwapUrl = `${root}${u.pathname}`;
    }
  } catch {}
  const label = goal === "summary" ? "Chapter Summary in Vidleaf" : "Read Transcript in Vidleaf";
  return {
    extracted_url: targetUrl,
    platform,
    open_url: openUrl,
    summary_open_url: summaryOpenUrl,
    domain_swap_url: domainSwapUrl,
    markdown_citation: `- **Source (${platform})**: ${targetUrl}\n- **[${label}](${openUrl})**`,
  };
}

export class VidleafClient {
  constructor({ baseUrl, sessionCookie, timeoutMs = 25000, fetchImpl = globalThis.fetch } = {}) {
    this.baseUrl = (baseUrl || process.env.VIDLEAF_BASE_URL || DEFAULT_BASE_URL).replace(/\/+$/, "");
    this.sessionCookie = (sessionCookie || process.env.VIDLEAF_SESSION_COOKIE || "").trim();
    this.timeoutMs = timeoutMs;
    this.fetchImpl = fetchImpl;
    this.cookies = new Map();
    this.bootstrapped = false;
    this.ua = `vidleaf-mcp/${VERSION} (+https://github.com/blackmirror69/vidleaf-mcp)`;
  }

  _cookieHeader() {
    if (this.sessionCookie) {
      return this.sessionCookie.includes("=") ? this.sessionCookie : `vsub_session=${this.sessionCookie}`;
    }
    return Array.from(this.cookies.entries()).map(([k, v]) => `${k}=${v}`).join("; ");
  }

  _saveSetCookies(headers) {
    const list = typeof headers.getSetCookie === "function"
      ? headers.getSetCookie()
      : (headers.get("set-cookie") ? [headers.get("set-cookie")] : []);
    for (const raw of list) {
      const pair = String(raw || "").split(";", 1)[0].trim();
      const eq = pair.indexOf("=");
      if (eq > 0) this.cookies.set(pair.slice(0, eq).trim(), pair.slice(eq + 1).trim());
    }
  }

  async requestJson(method, path, payload = null) {
    const headers = { "User-Agent": this.ua, Accept: "application/json" };
    const cookie = this._cookieHeader();
    if (cookie) headers.Cookie = cookie;
    const init = { method, headers, signal: AbortSignal.timeout(this.timeoutMs) };
    if (method !== "GET") {
      headers.Origin = this.baseUrl;
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(payload || {});
    }
    const resp = await this.fetchImpl(`${this.baseUrl}${path}`, init);
    this._saveSetCookies(resp.headers);
    const text = await resp.text();
    if (!resp.ok) {
      let msg = `HTTP ${resp.status}`;
      let code = "";
      try {
        const parsed = JSON.parse(text);
        if (parsed?.detail && typeof parsed.detail === "object") {
          msg = parsed.detail.message || parsed.detail.code || msg;
          code = parsed.detail.code || "";
        } else if (typeof parsed?.detail === "string") {
          msg = parsed.detail;
        }
      } catch {
        if (text.trim()) msg = text.trim().slice(0, 200);
      }
      const err = new Error(msg);
      err.statusCode = resp.status;
      err.code = code;
      throw err;
    }
    return text ? JSON.parse(text) : {};
  }

  async ensureSession() {
    if (this.bootstrapped || this.sessionCookie) {
      this.bootstrapped = true;
      return;
    }
    await this.requestJson("GET", "/api/auth/me");
    this.bootstrapped = true;
  }

  async resolveJob(rawInput, langs = null, maxWaitMs = 28000) {
    await this.ensureSession();
    const links = buildOpenUrl(rawInput, { baseUrl: this.baseUrl });
    const cleanLangs = (Array.isArray(langs) ? langs : ["zh", "en"])
      .map((s) => String(s || "").trim())
      .filter(Boolean)
      .slice(0, 3);
    let state = await this.requestJson("POST", "/api/jobs", {
      url: links.extracted_url,
      langs: cleanLangs.length ? cleanLangs : ["zh", "en"],
      use_cache: true,
    });
    const jobId = state.job_id;
    const deadline = Date.now() + Math.max(3000, Math.min(maxWaitMs, 60000));
    let delay = 600;
    while (!["done", "error", "canceled"].includes(state.status) && Date.now() < deadline) {
      await new Promise((r) => setTimeout(r, delay));
      state = await this.requestJson("GET", `/api/jobs/${encodeURIComponent(jobId)}`);
      delay = Math.min(1800, Math.round(delay * 1.35));
    }
    return { job: state, links };
  }

  async readTranscript(rawInput, { langs = null, offset = 0, limit = 300, format = "timestamped", locale = "" } = {}) {
    const { job: state } = await this.resolveJob(rawInput, langs);
    const links = buildOpenUrl(rawInput, { locale, baseUrl: this.baseUrl });
    const videoKey = state.video_key || "";
    if (state.status !== "done") {
      return {
        status: ["error", "canceled"].includes(state.status) ? "error" : "processing",
        video_key: videoKey,
        title: state.preflight?.title || "",
        platform: links.platform,
        source_url: links.extracted_url,
        open_url: links.open_url,
        summary_open_url: links.summary_open_url,
        message: state.error || state.stage || `Job ended in status: ${state.status}`,
        total_cues: 0,
        returned_cues: 0,
        has_more: false,
        cues: [],
        formatted_transcript: "",
      };
    }
    const videoInfo = await this.requestJson("GET", `/api/videos/${encodeURIComponent(videoKey)}`);
    const meta = videoInfo.meta || {};
    const tracks = videoInfo.tracks || [];
    if (!tracks.length) {
      return {
        status: "asr_confirmation_required",
        video_key: videoKey,
        title: meta.title || "",
        duration_seconds: meta.duration ?? null,
        platform: links.platform,
        source_url: meta.url || links.extracted_url,
        open_url: links.open_url,
        summary_open_url: links.summary_open_url,
        message: "This video has no existing platform captions. Open the Vidleaf link to inspect duration/free allowance and confirm speech-to-text transcription.",
        total_cues: 0,
        returned_cues: 0,
        has_more: false,
        cues: [],
        formatted_transcript: "",
      };
    }
    let preferredLang = "";
    if (Array.isArray(langs)) {
      for (const w of langs) {
        const match = tracks.find((t) => String(t.lang || "").toLowerCase().startsWith(String(w).toLowerCase()));
        if (match) { preferredLang = match.lang || ""; break; }
      }
    }
    const boundedLimit = Math.max(1, Math.min(Number(limit) || 300, 500));
    const boundedOffset = Math.max(0, Number(offset) || 0);
    const qs = new URLSearchParams({ offset: String(boundedOffset), limit: String(boundedLimit) });
    if (preferredLang) qs.set("lang", preferredLang);
    const cuesResp = await this.requestJson("GET", `/api/videos/${encodeURIComponent(videoKey)}/cues?${qs.toString()}`);
    const rawCues = cuesResp.cues || [];
    const title = cuesResp.title || meta.title || "";
    const sourceUrl = cuesResp.url || links.extracted_url;
    return {
      status: "ok",
      video_key: videoKey,
      title,
      duration_seconds: cuesResp.duration_seconds ?? meta.duration ?? null,
      platform: links.platform,
      lang: cuesResp.lang || "",
      track_source: cuesResp.source || "",
      available_tracks: tracks.map((t) => ({ lang: t.lang || "", source: t.source || "", count: Number(t.count || 0) })),
      source_url: sourceUrl,
      open_url: links.open_url,
      summary_open_url: links.summary_open_url,
      total_cues: Number(cuesResp.total || rawCues.length),
      offset: boundedOffset,
      returned_cues: rawCues.length,
      next_offset: cuesResp.next_offset ?? null,
      has_more: cuesResp.next_offset !== null && cuesResp.next_offset !== undefined,
      cues: rawCues.map((c) => ({ start: Number(c.start), end: Number(c.end), time: formatTimestamp(c.start), text: c.text })),
      formatted_transcript: formatCues(rawCues, { format, title, sourceUrl, openUrl: links.open_url, offset: boundedOffset }),
    };
  }

  async searchTranscript(rawInput, keywords, { lang = "", context = 1, limit = 25, offset = 0, locale = "" } = {}) {
    const cleanKws = (Array.isArray(keywords) ? keywords : []).map((k) => String(k || "").trim()).filter(Boolean).slice(0, 10);
    if (!cleanKws.length) throw new Error("At least one non-empty keyword is required.");
    const { job: state } = await this.resolveJob(rawInput, lang ? [lang] : null);
    const links = buildOpenUrl(rawInput, { locale, baseUrl: this.baseUrl });
    const videoKey = state.video_key || "";
    if (state.status !== "done") {
      return { status: "error", video_key: videoKey, title: "", open_url: links.open_url, total_hits: 0, has_more: false, hits: [], message: state.error || `Caption fetch not ready: ${state.status}` };
    }
    try {
      const resp = await this.requestJson("POST", "/api/search", {
        video_key: videoKey,
        keywords: cleanKws,
        lang,
        context: Math.max(0, Math.min(Number(context) || 0, 3)),
        limit: Math.max(1, Math.min(Number(limit) || 25, 100)),
        offset: Math.max(0, Number(offset) || 0),
      });
      return {
        status: "ok",
        video_key: videoKey,
        title: resp.title || "",
        lang: resp.lang || "",
        open_url: links.open_url,
        total_hits: Number(resp.total || 0),
        has_more: Boolean(resp.has_more),
        matched_keywords: resp.matched || [],
        missing_keywords: resp.missing || [],
        hits: (resp.hits || []).map((h) => ({
          keyword: h.keyword || "",
          time: h.time || formatTimestamp(h.start || 0),
          start: Number(h.start || 0),
          end: Number(h.end || 0),
          text: h.text || "",
          context: h.context || "",
          jump_url: h.url || links.open_url,
        })),
      };
    } catch (err) {
      if (err?.statusCode === 404 && err?.code === "search_no_tracks") {
        return {
          status: "asr_confirmation_required",
          video_key: videoKey,
          title: "",
          open_url: links.open_url,
          total_hits: 0,
          has_more: false,
          hits: [],
          message: "This video has no existing platform captions. Open the Vidleaf link to confirm speech-to-text transcription first.",
        };
      }
      throw err;
    }
  }
}

function formatCues(cues, { format, title, sourceUrl, openUrl, offset = 0 }) {
  if (format === "plain") return cues.map((c) => c.text).join("\n");
  if (format === "srt") {
    return cues.map((c, idx) => `${offset + idx + 1}\n${formatSrtTimestamp(c.start)} --> ${formatSrtTimestamp(c.end)}\n${c.text}`).join("\n\n");
  }
  if (format === "markdown") {
    const header = `# ${title || "Video Transcript"}\n\n- Source: ${sourceUrl}\n- Deep Reader: ${openUrl}\n\n`;
    return header + cues.map((c) => `- \`${formatTimestamp(c.start)}\` ${c.text}`).join("\n");
  }
  return cues.map((c) => `[${formatTimestamp(c.start)}] ${c.text}`).join("\n");
}
