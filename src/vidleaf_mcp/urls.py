"""Offline URL extraction, platform detection, and Vidleaf /open deep-link builder."""

from __future__ import annotations

import base64
import json
import re
from urllib.parse import parse_qs, parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

from . import DEFAULT_BASE_URL

ALLOWED_LOCALES = ("zh", "zh-Hant", "en", "pt-BR", "ja", "es")
ALLOWED_GOALS = ("transcript", "summary")
MAX_SHARE_INPUT = 4096
MAX_BILI_DEEP_LINK_INPUT = 8192

_URL_RE = re.compile(r"https?://[A-Za-z0-9\-._~:/?#@!$&'*+,;=%]+", re.IGNORECASE)
_BILI_DEEP_RE = re.compile(
    r"bilibili://video/(BV[0-9A-Za-z]{10}|av[1-9][0-9]{0,19}|[1-9][0-9]{0,19})(?:[/?#]([A-Za-z0-9\-._~:/?#@!$&'*+,;=%]*))?",
    re.IGNORECASE,
)
_BARE_HOST_URL_RE = re.compile(
    r"(?<![A-Za-z0-9@:/\\?=#%.-])(?://)?"
    r"((?:(?:www|m|mobile|music|player|vm|vt|web|v)\.)?"
    r"(?:youtube\.com|youtu\.be|youtube-nocookie\.com|bilibili\.com|b23\.tv|bilibili\.tv|biliintl\.com|bili\.im|bili2233\.cn|"
    r"tiktok\.com|vimeo\.com|douyin\.com|iesdouyin\.com|xiaohongshu\.com|rednote\.com|xhslink\.com|xhslink\.cn|"
    r"facebook\.com|fb\.watch|fb\.com|x\.com|twitter\.com|t\.co)/[A-Za-z0-9\-._~:/?#@!$&'*+,;=%]+)",
    re.IGNORECASE,
)
_BV_RE = re.compile(r"(?<![A-Za-z0-9])(BV[0-9A-Za-z]{10})(?:(?:/p=|[?&]p=)([1-9][0-9]{0,3}))?(?![A-Za-z0-9])")
_AV_RE = re.compile(r"(?<![A-Za-z0-9])av([1-9][0-9]{0,19})(?:(?:/p=|[?&]p=)([1-9][0-9]{0,3}))?(?![0-9])", re.IGNORECASE)
_TRAILING_PUNCT = ".,;:!?'"


def _parse_valid_part(raw_p: str | None) -> int | None:
    if not raw_p or not re.fullmatch(r"[1-9][0-9]{0,3}", raw_p):
        return None
    val = int(raw_p)
    return val if 1 <= val <= 1000 else None


def _extract_h5awaken_part(query_str: str) -> int | None:
    awaken_vals = [v for k, v in parse_qsl(query_str, keep_blank_values=True) if k == "h5awaken" and v]
    if len(awaken_vals) != 1:
        return None
    val = unquote(awaken_vals[0]).strip() if "%" in awaken_vals[0] else awaken_vals[0].strip()
    b64 = val.replace(" ", "+").replace("-", "+").replace("_", "/")
    if not b64 or len(b64) % 4 == 1 or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", b64):
        return None
    b64 += "=" * ((4 - len(b64) % 4) % 4)
    try:
        decoded = base64.b64decode(b64, validate=True).decode("utf-8").strip()
    except (ValueError, UnicodeDecodeError):
        return None
    open_url = ""
    if decoded.startswith("{"):
        try:
            obj = json.loads(decoded)
        except ValueError:
            return None
        if isinstance(obj, dict) and isinstance(obj.get("open_app_url"), str):
            open_url = obj["open_app_url"].strip()
    else:
        vals = [v.strip() for k, v in parse_qsl(decoded.lstrip("?"), keep_blank_values=True) if k == "open_app_url" and v.strip()]
        if len(vals) == 1:
            open_url = vals[0]
    if re.match(r"^https?%3a", open_url, re.IGNORECASE):
        open_url = unquote(open_url).strip()
    if not open_url:
        return None
    try:
        inner_qs = urlsplit(open_url).query
    except ValueError:
        return None
    p_vals = [v for k, v in parse_qsl(inner_qs, keep_blank_values=True) if k == "p"]
    return _parse_valid_part(p_vals[0]) if len(p_vals) == 1 else None


def _resolve_bili_deep_link(raw_id: str, tail: str) -> str:
    vid = f"BV{raw_id[2:]}" if raw_id.lower().startswith("bv") else (
        f"av{raw_id[2:]}" if raw_id.lower().startswith("av") else f"av{raw_id}"
    )
    query_str = tail.split("#", 1)[0].lstrip("/?") if tail else ""
    p_vals = [v.strip() for k, v in parse_qsl(query_str, keep_blank_values=True) if k == "p" and v.strip()]
    part = _parse_valid_part(p_vals[0]) if len(p_vals) == 1 else _extract_h5awaken_part(query_str)
    q_items: list[tuple[str, str]] = []
    if part and part > 1:
        q_items.append(("p", str(part)))
    t_vals = [v.strip() for k, v in parse_qsl(query_str, keep_blank_values=True) if k == "t" and re.fullmatch(r"[0-9]+", v.strip())]
    if t_vals and int(t_vals[0]) > 0:
        q_items.append(("t", t_vals[0]))
    else:
        sp = [v.strip() for k, v in parse_qsl(query_str, keep_blank_values=True) if k == "start_progress" and re.fullmatch(r"[0-9]+", v.strip())]
        if sp and int(sp[0]) >= 1000:
            q_items.append(("t", str(int(sp[0]) // 1000)))
    suffix = f"?{urlencode(q_items)}" if q_items else ""
    return f"https://www.bilibili.com/video/{vid}{suffix}"


def extract_video_url(raw_input: str) -> str:
    """Extract and clean a single supported video URL, deep link, or BV/av ID from raw text or mobile share copy."""
    text = (raw_input or "").strip()
    if not text:
        raise ValueError("Video URL or share text cannot be empty.")
    has_bili_deep = "bilibili://video/" in text.lower()
    limit = MAX_BILI_DEEP_LINK_INPUT if has_bili_deep else MAX_SHARE_INPUT
    if len(text) > limit:
        raise ValueError(f"Input exceeds {limit} characters; pass a single video URL or share snippet.")

    if has_bili_deep:
        deep_match = _BILI_DEEP_RE.search(text)
        if deep_match:
            return _resolve_bili_deep_link(deep_match.group(1), (deep_match.group(2) or "").rstrip(_TRAILING_PUNCT))

    matches = [m.group(0).rstrip(_TRAILING_PUNCT) for m in _URL_RE.finditer(text)]
    if matches:
        for candidate in matches:
            if detect_platform(candidate) != "unknown":
                return candidate
        return matches[0]

    for bare_match in _BARE_HOST_URL_RE.finditer(text):
        candidate = "https://" + bare_match.group(1).rstrip(_TRAILING_PUNCT)
        if detect_platform(candidate) != "unknown":
            return candidate

    bv_match = _BV_RE.search(text)
    if bv_match:
        part = _parse_valid_part(bv_match.group(2))
        suffix = f"?p={part}" if part and part > 1 else ""
        return f"https://www.bilibili.com/video/{bv_match.group(1)}{suffix}"
    av_match = _AV_RE.search(text)
    if av_match:
        part = _parse_valid_part(av_match.group(2))
        suffix = f"?p={part}" if part and part > 1 else ""
        return f"https://www.bilibili.com/video/av{av_match.group(1)}{suffix}"

    raise ValueError(
        "No supported video URL found. Provide a public link from YouTube, Bilibili, "
        "TikTok, Vimeo, Facebook, Douyin, Xiaohongshu, or X (Twitter)."
    )


def detect_platform(url: str) -> str:
    """Identify the canonical platform name from a URL."""
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return "unknown"
    if host.startswith("www.") or host.startswith("m."):
        bare = host.split(".", 1)[1]
    else:
        bare = host

    if bare in ("youtube.com", "youtu.be", "youtube-nocookie.com") or host == "music.youtube.com":
        return "youtube"
    if bare in ("bilibili.com", "b23.tv", "bilibili.tv", "biliintl.com", "bili.im", "bili2233.cn"):
        return "bilibili"
    if bare == "tiktok.com" or host in ("vm.tiktok.com", "vt.tiktok.com"):
        return "tiktok"
    if bare == "vimeo.com" or host == "player.vimeo.com":
        return "vimeo"
    if bare in ("douyin.com", "iesdouyin.com") or host == "v.douyin.com":
        return "douyin"
    if bare in ("xiaohongshu.com", "rednote.com", "xhslink.com", "xhslink.cn"):
        return "xiaohongshu"
    if bare in ("facebook.com", "fb.watch") or host in ("web.facebook.com", "fb.com"):
        return "facebook"
    if bare in ("x.com", "twitter.com", "t.co") or host in ("mobile.twitter.com", "mobile.x.com"):
        return "x"
    return "unknown"


def normalize_locale(locale: str | None) -> str:
    if not locale:
        return ""
    val = locale.strip()
    if val == "zh-CN":
        return "zh"
    if val not in ALLOWED_LOCALES:
        raise ValueError(f"Unsupported locale {locale!r}; choose from {', '.join(ALLOWED_LOCALES)}.")
    return val


def build_open_url(
    raw_input: str,
    *,
    goal: str = "transcript",
    locale: str = "",
    start_seconds: int | None = None,
    base_url: str = DEFAULT_BASE_URL,
) -> dict:
    """Build Vidleaf /open handoff URL, optional domain-swap shortcut, and Markdown citation."""
    if goal not in ALLOWED_GOALS:
        raise ValueError(f"Invalid goal {goal!r}; expected 'transcript' or 'summary'.")
    norm_locale = normalize_locale(locale)
    extracted = extract_video_url(raw_input)
    platform = detect_platform(extracted)

    target_url = extracted
    if start_seconds is not None and start_seconds > 0 and platform in ("youtube", "bilibili"):
        parts = urlsplit(extracted)
        qs = parse_qs(parts.query, keep_blank_values=True)
        qs["t"] = [str(int(start_seconds))]
        new_query = urlencode(qs, doseq=True)
        target_url = urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, ""))

    root = base_url.rstrip("/")
    params: list[tuple[str, str]] = [("url", target_url)]
    if norm_locale:
        params.append(("locale", norm_locale))
    if goal == "summary":
        params.append(("goal", "summary"))
    open_url = f"{root}/open?{urlencode(params, quote_via=quote)}"

    summary_params = [("url", target_url)]
    if norm_locale:
        summary_params.append(("locale", norm_locale))
    summary_params.append(("goal", "summary"))
    summary_open_url = f"{root}/open?{urlencode(summary_params, quote_via=quote)}"

    domain_swap_url = _domain_swap_shortcut(target_url, platform, root)
    action_label = "Chapter Summary in Vidleaf" if goal == "summary" else "Read Transcript in Vidleaf"
    markdown_citation = f"- **Source ({platform})**: {target_url}\n- **[{action_label}]({open_url})**"
    return {
        "extracted_url": target_url,
        "platform": platform,
        "open_url": open_url,
        "summary_open_url": summary_open_url,
        "domain_swap_url": domain_swap_url,
        "markdown_citation": markdown_citation,
    }


def _domain_swap_shortcut(url: str, platform: str, root: str) -> str | None:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if platform == "youtube" and host in ("www.youtube.com", "youtube.com", "m.youtube.com"):
        if parts.path in ("/watch",) or parts.path.startswith(("/shorts/", "/live/", "/embed/")):
            suffix = f"{parts.path}?{parts.query}" if parts.query else parts.path
            return f"{root}{suffix}"
    if platform == "bilibili" and host in ("www.bilibili.com", "bilibili.com", "m.bilibili.com"):
        if parts.path.startswith(("/video/", "/bangumi/play/", "/cheese/play/")):
            suffix = f"{parts.path}?{parts.query}" if parts.query else parts.path
            return f"{root}{suffix}"
    if platform == "x" and host in ("x.com", "www.x.com", "twitter.com", "www.twitter.com"):
        if "/status/" in parts.path or parts.path.startswith("/i/status/"):
            return f"{root}{parts.path}"
    return None


def format_timestamp(seconds: float) -> str:
    total = max(0, int(seconds))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def format_srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"
