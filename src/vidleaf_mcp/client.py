"""Zero-dependency HTTP client for Vidleaf public & anonymous caption endpoints."""

from __future__ import annotations

import http.cookiejar
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from . import DEFAULT_BASE_URL, __version__
from .urls import build_open_url, format_srt_timestamp, format_timestamp, normalize_locale


class VidleafError(RuntimeError):
    def __init__(self, message: str, *, status_code: int = 0, code: str = "") -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class VidleafClient:
    """Session-aware client for https://vidleaf.app anonymous caption & search APIs."""

    def __init__(
        self,
        base_url: str | None = None,
        session_cookie: str | None = None,
        timeout: float = 25.0,
    ) -> None:
        self.base_url = (base_url or os.environ.get("VIDLEAF_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.session_cookie = (session_cookie or os.environ.get("VIDLEAF_SESSION_COOKIE") or "").strip()
        self.timeout = timeout
        self._jar = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self._jar))
        self._bootstrapped = False
        self._ua = f"vidleaf-mcp/{__version__} (+https://github.com/blackmirror69/vidleaf-mcp)"

    def _request_json(self, method: str, path: str, payload: dict | None = None) -> Any:
        url = f"{self.base_url}{path}"
        headers = {
            "User-Agent": self._ua,
            "Accept": "application/json",
        }
        if self.session_cookie:
            headers["Cookie"] = (
                self.session_cookie
                if "=" in self.session_cookie
                else f"vsub_session={self.session_cookie}"
            )
        data: bytes | None = None
        if method != "GET":
            headers["Origin"] = self.base_url
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload or {}, ensure_ascii=False).encode("utf-8")

        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with self._opener.open(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            detail_msg = f"HTTP {exc.code}"
            err_code = ""
            try:
                parsed = json.loads(body)
                detail = parsed.get("detail")
                if isinstance(detail, dict):
                    detail_msg = detail.get("message") or detail.get("code") or detail_msg
                    err_code = detail.get("code") or ""
                elif isinstance(detail, str):
                    detail_msg = detail
            except json.JSONDecodeError:
                if body.strip():
                    detail_msg = body.strip()[:200]
            raise VidleafError(detail_msg, status_code=exc.code, code=err_code) from None
        except urllib.error.URLError as exc:
            raise VidleafError(f"Network error contacting {self.base_url}: {exc.reason}") from None

    def ensure_session(self) -> None:
        if self._bootstrapped or self.session_cookie:
            self._bootstrapped = True
            return
        self._request_json("GET", "/api/auth/me")
        self._bootstrapped = True

    def resolve_job(self, raw_input: str, langs: list[str] | None = None, max_wait_seconds: float = 28.0) -> dict:
        """Submit or reuse a caption-fetch job and wait until terminal state."""
        self.ensure_session()
        links = build_open_url(raw_input, base_url=self.base_url)
        clean_langs = [x.strip() for x in (langs or ["zh", "en"]) if x and x.strip()][:3] or ["zh", "en"]
        job = self._request_json(
            "POST",
            "/api/jobs",
            {"url": links["extracted_url"], "langs": clean_langs, "use_cache": True},
        )
        job_id = job["job_id"]
        state = job
        if state.get("status") not in ("done", "error", "canceled"):
            deadline = time.monotonic() + max(3.0, min(max_wait_seconds, 60.0))
            delay = 0.6
            while time.monotonic() < deadline:
                time.sleep(delay)
                state = self._request_json("GET", f"/api/jobs/{urllib.parse.quote(job_id)}")
                if state.get("status") in ("done", "error", "canceled"):
                    break
                delay = min(1.8, delay * 1.35)
        return {"job": state, "links": links}

    def read_transcript(
        self,
        raw_input: str,
        *,
        langs: list[str] | None = None,
        offset: int = 0,
        limit: int = 300,
        output_format: str = "timestamped",
        locale: str = "",
    ) -> dict:
        resolved = self.resolve_job(raw_input, langs=langs)
        state = resolved["job"]
        links = build_open_url(raw_input, locale=locale, base_url=self.base_url)
        video_key = state.get("video_key") or ""
        status = state.get("status") or "unknown"

        if status not in ("done",):
            return {
                "status": "error" if status in ("error", "canceled") else "processing",
                "video_key": video_key,
                "title": (state.get("preflight") or {}).get("title") or "",
                "platform": links["platform"],
                "source_url": links["extracted_url"],
                "open_url": links["open_url"],
                "summary_open_url": links["summary_open_url"],
                "message": state.get("error") or state.get("stage") or f"Job ended in status: {status}",
                "total_cues": 0,
                "returned_cues": 0,
                "has_more": False,
                "cues": [],
                "formatted_transcript": "",
            }

        video_info = self._request_json("GET", f"/api/videos/{urllib.parse.quote(video_key)}")
        meta = video_info.get("meta") or {}
        tracks = video_info.get("tracks") or []
        if not tracks:
            return {
                "status": "asr_confirmation_required",
                "video_key": video_key,
                "title": meta.get("title") or "",
                "duration_seconds": meta.get("duration"),
                "platform": links["platform"],
                "source_url": meta.get("url") or links["extracted_url"],
                "open_url": links["open_url"],
                "summary_open_url": links["summary_open_url"],
                "message": (
                    "This video or podcast episode has no existing platform captions. To avoid unexpected audio billing, "
                    "open the Vidleaf link to inspect duration/free allowance and confirm speech-to-text transcription."
                ),
                "total_cues": 0,
                "returned_cues": 0,
                "has_more": False,
                "cues": [],
                "formatted_transcript": "",
            }

        preferred_lang = ""
        if langs:
            for wanted in langs:
                for tr in tracks:
                    if (tr.get("lang") or "").lower().startswith(wanted.lower()):
                        preferred_lang = tr.get("lang") or ""
                        break
                if preferred_lang:
                    break

        bounded_limit = max(1, min(int(limit), 500))
        bounded_offset = max(0, int(offset))
        qs = urllib.parse.urlencode(
            {"offset": bounded_offset, "limit": bounded_limit, **({"lang": preferred_lang} if preferred_lang else {})}
        )
        cues_resp = self._request_json("GET", f"/api/videos/{urllib.parse.quote(video_key)}/cues?{qs}")
        raw_cues = cues_resp.get("cues") or []
        total = int(cues_resp.get("total") or len(raw_cues))
        next_offset = cues_resp.get("next_offset")
        formatted = _format_cues(
            raw_cues,
            output_format=output_format,
            title=cues_resp.get("title") or meta.get("title") or "",
            source_url=cues_resp.get("url") or links["extracted_url"],
            open_url=links["open_url"],
            offset=bounded_offset,
        )
        return {
            "status": "ok",
            "video_key": video_key,
            "title": cues_resp.get("title") or meta.get("title") or "",
            "duration_seconds": cues_resp.get("duration_seconds") or meta.get("duration"),
            "platform": links["platform"],
            "lang": cues_resp.get("lang") or "",
            "track_source": cues_resp.get("source") or "",
            "available_tracks": [
                {"lang": t.get("lang", ""), "source": t.get("source", ""), "count": int(t.get("count") or 0)}
                for t in tracks
            ],
            "source_url": cues_resp.get("url") or links["extracted_url"],
            "open_url": links["open_url"],
            "summary_open_url": links["summary_open_url"],
            "total_cues": total,
            "offset": bounded_offset,
            "returned_cues": len(raw_cues),
            "next_offset": next_offset,
            "has_more": next_offset is not None,
            "cues": [
                {"start": float(c["start"]), "end": float(c["end"]), "time": format_timestamp(c["start"]), "text": c["text"]}
                for c in raw_cues
            ],
            "formatted_transcript": formatted,
        }

    def search_transcript(
        self,
        raw_input: str,
        keywords: list[str],
        *,
        lang: str = "",
        context: int = 1,
        limit: int = 25,
        offset: int = 0,
        locale: str = "",
    ) -> dict:
        clean_kws = [k.strip() for k in keywords if k and k.strip()][:10]
        if not clean_kws:
            raise ValueError("At least one non-empty keyword is required.")
        resolved = self.resolve_job(raw_input, langs=[lang] if lang else None)
        state = resolved["job"]
        links = build_open_url(raw_input, locale=locale, base_url=self.base_url)
        video_key = state.get("video_key") or ""
        if state.get("status") != "done":
            return {
                "status": "error",
                "video_key": video_key,
                "title": "",
                "open_url": links["open_url"],
                "total_hits": 0,
                "has_more": False,
                "hits": [],
                "message": state.get("error") or f"Caption fetch not ready: {state.get('status')}",
            }
        try:
            resp = self._request_json(
                "POST",
                "/api/search",
                {
                    "video_key": video_key,
                    "keywords": clean_kws,
                    "lang": lang,
                    "context": max(0, min(int(context), 3)),
                    "limit": max(1, min(int(limit), 100)),
                    "offset": max(0, int(offset)),
                },
            )
        except VidleafError as exc:
            if exc.status_code == 404 and exc.code == "search_no_tracks":
                return {
                    "status": "asr_confirmation_required",
                    "video_key": video_key,
                    "title": "",
                    "open_url": links["open_url"],
                    "total_hits": 0,
                    "has_more": False,
                    "hits": [],
                    "message": (
                        "This video or podcast episode has no existing platform captions. Open the Vidleaf link to confirm "
                        "speech-to-text transcription first."
                    ),
                }
            raise

        norm_locale = normalize_locale(locale)
        resp_lang = resp.get("lang") or ""
        if norm_locale in ("en", "es", "ja", "pt-BR", "zh-Hant"):
            reader_prefix = f"{self.base_url}/{norm_locale}/"
        elif norm_locale == "zh":
            reader_prefix = f"{self.base_url}/?ui=zh"
        else:
            reader_prefix = f"{self.base_url}/"

        hits = []
        for h in (resp.get("hits") or []):
            start_val = float(h.get("start", 0.0))
            end_val = float(h.get("end", 0.0))
            if video_key:
                t_num = round(max(0.0, start_val), 3)
                t_str = str(int(t_num)) if t_num == int(t_num) else f"{t_num:.3f}".rstrip("0").rstrip(".")
                q_pairs: list[tuple[str, str]] = []
                if resp_lang:
                    q_pairs.append(("lang", resp_lang))
                q_pairs.append(("t", t_str))
                reader_jump_url = (
                    f"{reader_prefix}#/v/{urllib.parse.quote(video_key, safe='')}"
                    f"?{urllib.parse.urlencode(q_pairs, quote_via=urllib.parse.quote)}"
                )
            else:
                reader_jump_url = links["open_url"]
            hits.append(
                {
                    "keyword": h.get("keyword", ""),
                    "time": h.get("time") or format_timestamp(start_val),
                    "start": start_val,
                    "end": end_val,
                    "text": h.get("text", ""),
                    "context": h.get("context", ""),
                    "jump_url": h.get("url") or reader_jump_url,
                    "reader_jump_url": reader_jump_url,
                }
            )
        return {
            "status": "ok",
            "video_key": video_key,
            "title": resp.get("title") or "",
            "lang": resp.get("lang") or "",
            "open_url": links["open_url"],
            "total_hits": int(resp.get("total") or 0),
            "has_more": bool(resp.get("has_more")),
            "matched_keywords": resp.get("matched") or [],
            "missing_keywords": resp.get("missing") or [],
            "hits": hits,
        }


def _format_cues(
    cues: list[dict],
    *,
    output_format: str,
    title: str,
    source_url: str,
    open_url: str,
    offset: int = 0,
) -> str:
    if output_format == "plain":
        return "\n".join(c["text"] for c in cues)
    if output_format == "srt":
        blocks = []
        for idx, c in enumerate(cues, start=offset + 1):
            blocks.append(
                f"{idx}\n{format_srt_timestamp(c['start'])} --> {format_srt_timestamp(c['end'])}\n{c['text']}"
            )
        return "\n\n".join(blocks)
    lines = [f"[{format_timestamp(c['start'])}] {c['text']}" for c in cues]
    if output_format == "markdown":
        header = f"# {title or 'Video Transcript'}\n\n- Source: {source_url}\n- Deep Reader: {open_url}\n\n"
        return header + "\n".join(f"- `{format_timestamp(c['start'])}` {c['text']}" for c in cues)
    return "\n".join(lines)
