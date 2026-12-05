"""Offline URL extraction, platform detection, and Vidleaf /open deep-link builder."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, quote, urlencode, urlsplit, urlunsplit

from . import DEFAULT_BASE_URL

ALLOWED_LOCALES = ("zh", "zh-Hant", "en", "pt-BR", "ja", "es")
ALLOWED_GOALS = ("transcript", "summary")

_URL_RE = re.compile(r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'*+,;=%]+", re.IGNORECASE)
_BV_RE = re.compile(r"\b(BV[0-9A-Za-z]{10})\b")
_AV_RE = re.compile(r"\bav([1-9][0-9]{0,19})\b", re.IGNORECASE)
_TRAILING_PUNCT = ".,;:!?，。；：！？、)】》’”'\"]"


def extract_video_url(raw_input: str) -> str:
    """Extract and clean a single supported video URL or BV/av ID from raw text or mobile share copy."""
    text = (raw_input or "").strip()
    if not text:
        raise ValueError("Video URL or share text cannot be empty.")
    if len(text) > 4096:
        raise ValueError("Input exceeds 4096 characters; pass a single video URL or share snippet.")

    matches = [m.group(0).rstrip(_TRAILING_PUNCT) for m in _URL_RE.finditer(text)]
    if matches:
        for candidate in matches:
            if detect_platform(candidate) != "unknown":
                return candidate
        return matches[0]

    bv_match = _BV_RE.search(text)
    if bv_match:
        return f"https://www.bilibili.com/video/{bv_match.group(1)}"
    av_match = _AV_RE.search(text)
    if av_match:
        return f"https://www.bilibili.com/video/av{av_match.group(1)}"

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
    markdown_citation = (
        f"- **Source ({platform})**: {target_url}\n"
        f"- **[{action_label}]({open_url})**"
    )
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
