"""TDQS-optimized MCP tool definitions, schemas, annotations, and execution handlers."""

from __future__ import annotations

from typing import Any

from .client import VidleafClient
from .urls import ALLOWED_GOALS, ALLOWED_LOCALES, build_open_url

TOOLS: list[dict[str, Any]] = [
    {
        "name": "read_video_transcript",
        "title": "Read Video Transcript",
        "description": (
            "Fetch timestamped subtitles, captions, or Podcasting 2.0 <podcast:transcript> tracks and metadata "
            "across 14 public video and podcast platforms — YouTube, Bilibili, TikTok, Vimeo, Facebook, Douyin, "
            "Xiaohongshu (RedNote), X (Twitter), Xiaoyuzhou, Ximalaya, Apple Podcasts, public Podcast RSS, "
            "Toutiao/Xigua, and CCTV — via Vidleaf (https://vidleaf.app). "
            "Use when summarizing, translating, or reading full/paginated video or podcast transcripts. "
            "Existing platform captions and Podcasting 2.0 <podcast:transcript> feeds load free without ASR confirmation. "
            "To locate specific quotes without loading the full track, use `search_video_transcript` instead; "
            "to generate a reader handoff link offline without network calls, use `build_vidleaf_open_link` instead. "
            "Never triggers paid audio transcription automatically: captionless podcasts and videos return "
            "`status='asr_confirmation_required'` with an `open_url` where the user can confirm speech-to-text."
        ),
        "annotations": {
            "title": "Read Video Transcript",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["url"],
            "properties": {
                "url": {
                    "type": "string",
                    "description": (
                        "Public video or podcast URL, Bilibili BV/av ID, bilibili:// or biliintl:// deep link, or full mobile share text "
                        "(YouTube, Bilibili, TikTok, Vimeo, Facebook/Reels, Douyin, Xiaohongshu/RedNote, X/Twitter, "
                        "Xiaoyuzhou, Ximalaya, Apple Podcasts, Podcast RSS, Toutiao/Xigua, or CCTV)."
                    ),
                },
                "langs": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 3,
                    "default": ["zh", "en"],
                    "description": "Up to 3 preferred BCP-47 language prefixes ordered by priority (e.g. ['zh', 'en']).",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Zero-based cue index to start reading from when paginating long videos.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 300,
                    "description": "Maximum number of subtitle cues to return in this page (1–500).",
                },
                "format": {
                    "type": "string",
                    "enum": ["timestamped", "markdown", "srt", "plain"],
                    "default": "timestamped",
                    "description": "Formatting style for `formatted_transcript`.",
                },
                "locale": {
                    "type": "string",
                    "enum": ["", *ALLOWED_LOCALES],
                    "default": "",
                    "description": "Optional Vidleaf UI locale for the returned `open_url` handoff link.",
                },
            },
        },
        "outputSchema": {
            "type": "object",
            "required": ["status", "video_key", "open_url", "summary_open_url", "total_cues", "returned_cues", "has_more", "cues", "formatted_transcript"],
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["ok", "asr_confirmation_required", "processing", "error"],
                    "description": "Outcome of caption retrieval.",
                },
                "video_key": {"type": "string", "description": "Canonical Vidleaf video identifier."},
                "title": {"type": "string", "description": "Source video title."},
                "duration_seconds": {"type": ["number", "null"], "description": "Video duration in seconds when known."},
                "platform": {"type": "string", "description": "Detected canonical video or podcast platform across the 14 supported platforms."},
                "lang": {"type": "string", "description": "Selected subtitle track language code."},
                "track_source": {"type": "string", "description": "Track origin (official, auto, Podcasting 2.0 podcast:transcript, or cached ASR)."},
                "available_tracks": {
                    "type": "array",
                    "description": "All available subtitle tracks on this video.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "lang": {"type": "string", "description": "Track language code."},
                            "source": {"type": "string", "description": "Track origin."},
                            "count": {"type": "integer", "description": "Total cues in track."},
                        },
                    },
                },
                "source_url": {"type": "string", "description": "Normalized original video URL."},
                "open_url": {"type": "string", "description": "Direct Vidleaf deep-reading URL (`https://vidleaf.app/open?url=...`)."},
                "summary_open_url": {"type": "string", "description": "Direct Vidleaf AI chapter-summary URL (`&goal=summary`)."},
                "message": {"type": "string", "description": "Guidance message when ASR confirmation is required or an error occurred."},
                "total_cues": {"type": "integer", "description": "Total subtitle cues in the selected track."},
                "offset": {"type": "integer", "description": "Starting cue index of this page."},
                "returned_cues": {"type": "integer", "description": "Number of cues returned in this response."},
                "next_offset": {"type": ["integer", "null"], "description": "Next `offset` value if `has_more` is true, else null."},
                "has_more": {"type": "boolean", "description": "Whether additional cues remain after this page."},
                "cues": {
                    "type": "array",
                    "description": "Timestamped subtitle segments.",
                    "items": {
                        "type": "object",
                        "required": ["start", "end", "time", "text"],
                        "properties": {
                            "start": {"type": "number", "description": "Start time in seconds."},
                            "end": {"type": "number", "description": "End time in seconds."},
                            "time": {"type": "string", "description": "Human-readable MM:SS or HH:MM:SS timestamp."},
                            "text": {"type": "string", "description": "Subtitle line text."},
                        },
                    },
                },
                "formatted_transcript": {"type": "string", "description": "Ready-to-read transcript formatted per `format`."},
            },
        },
    },
    {
        "name": "search_video_transcript",
        "title": "Search Video Transcript",
        "description": (
            "Search case-insensitive keywords or exact phrases inside captions or Podcasting 2.0 <podcast:transcript> tracks "
            "across all 14 supported video and podcast platforms (YouTube, Bilibili, TikTok, Vimeo, Facebook, Douyin, "
            "Xiaohongshu, X, Xiaoyuzhou, Ximalaya, Apple Podcasts, public Podcast RSS, Toutiao/Xigua, and CCTV) via Vidleaf "
            "(https://vidleaf.app), returning timestamped matches with surrounding context lines. "
            "Use when verifying exact quotes, locating specific topics, or jumping to timestamps in long lectures or podcast episodes "
            "without loading the entire transcript. Captionless podcasts and videos return `status='asr_confirmation_required'` "
            "with a confirmation-gated `open_url` handoff. For full-transcript reading or summarization, use "
            "`read_video_transcript` instead."
        ),
        "annotations": {
            "title": "Search Video Transcript",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["url", "keywords"],
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Public video or podcast URL, Bilibili BV/av ID, app deep link, or mobile share text across any of the 14 supported platforms.",
                },
                "keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10,
                    "description": "1 to 10 keywords or exact phrases (each <= 80 chars) to match against captions.",
                },
                "lang": {
                    "type": "string",
                    "default": "",
                    "description": "Optional subtitle track language code; defaults to primary track.",
                },
                "context": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 3,
                    "default": 1,
                    "description": "Number of neighboring subtitle lines (0–3) to include before and after each match.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum matches to return (1–100).",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Zero-based hit offset for paginating large result sets.",
                },
                "locale": {
                    "type": "string",
                    "enum": ["", *ALLOWED_LOCALES],
                    "default": "",
                    "description": "Optional Vidleaf UI locale for `open_url`.",
                },
            },
        },
        "outputSchema": {
            "type": "object",
            "required": ["status", "video_key", "open_url", "total_hits", "has_more", "hits"],
            "properties": {
                "status": {"type": "string", "enum": ["ok", "asr_confirmation_required", "error"], "description": "Search outcome."},
                "video_key": {"type": "string", "description": "Canonical Vidleaf video identifier."},
                "title": {"type": "string", "description": "Source video title."},
                "lang": {"type": "string", "description": "Searched subtitle track language."},
                "open_url": {"type": "string", "description": "Direct Vidleaf deep-reading URL."},
                "total_hits": {"type": "integer", "description": "Total matching lines across the full track."},
                "has_more": {"type": "boolean", "description": "Whether additional hits exist past `offset + limit`."},
                "matched_keywords": {"type": "array", "items": {"type": "string"}, "description": "Keywords that matched at least once."},
                "missing_keywords": {"type": "array", "items": {"type": "string"}, "description": "Keywords with zero matches."},
                "message": {"type": "string", "description": "Diagnostic or ASR confirmation guidance when applicable."},
                "hits": {
                    "type": "array",
                    "description": "Timestamped caption matches.",
                    "items": {
                        "type": "object",
                        "required": ["keyword", "time", "start", "end", "text", "context", "jump_url", "reader_jump_url"],
                        "properties": {
                            "keyword": {"type": "string", "description": "Matched keyword or phrase."},
                            "time": {"type": "string", "description": "Formatted timestamp."},
                            "start": {"type": "number", "description": "Start time in seconds."},
                            "end": {"type": "number", "description": "End time in seconds."},
                            "text": {"type": "string", "description": "Matched caption line."},
                            "context": {"type": "string", "description": "Surrounding caption context."},
                            "jump_url": {"type": "string", "description": "Direct timestamped playback link."},
                            "reader_jump_url": {
                                "type": "string",
                                "description": "Direct timestamped Vidleaf deep-reader URL (`#/v/<video_key>?lang=...&t=...`).",
                            },
                        },
                    },
                },
            },
        },
    },
    {
        "name": "build_vidleaf_open_link",
        "title": "Build Vidleaf Deep-Reading Link",
        "description": (
            "Offline-normalize any video or podcast link, app deep link, single-hop interstitial redirector, schemeless URL, "
            "or mobile share snippet across all 14 supported platforms (YouTube, Bilibili, TikTok, Vimeo, Facebook, Douyin, "
            "Xiaohongshu, X, Xiaoyuzhou, Ximalaya, Apple Podcasts, public Podcast RSS, Toutiao/Xigua, and CCTV) into a direct "
            "Vidleaf reader URL (`https://vidleaf.app/open?url=...`), optional domain-swap shortcut, and Markdown citation "
            "without making network requests. Use when generating clickable deep-reading links, AI chapter-summary handoffs "
            "(`goal='summary'`), confirmation-gated speech transcription handoffs (`open_url`) for captionless podcasts/videos, "
            "or Obsidian/Notion citations. To fetch actual subtitle or podcast transcript text, use `read_video_transcript` instead."
        ),
        "annotations": {
            "title": "Build Vidleaf Deep-Reading Link",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["url"],
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Video or podcast URL, Bilibili BV/av ID, bilibili:// or biliintl:// deep link, or pasted mobile share text across all 14 supported platforms.",
                },
                "goal": {
                    "type": "string",
                    "enum": list(ALLOWED_GOALS),
                    "default": "transcript",
                    "description": "Target reader view: 'transcript' for interactive captions or 'summary' for AI chapter outline.",
                },
                "locale": {
                    "type": "string",
                    "enum": ["", *ALLOWED_LOCALES],
                    "default": "",
                    "description": "Optional Vidleaf interface locale (zh, zh-Hant, en, es, ja, pt-BR).",
                },
                "start_seconds": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 604800,
                    "description": "Optional playback timestamp in seconds (`t=`) for YouTube and Bilibili links; when omitted, existing `?t=`, `?start=`, or `#t=` timestamps are preserved.",
                },
            },
        },
        "outputSchema": {
            "type": "object",
            "required": ["extracted_url", "platform", "open_url", "summary_open_url", "domain_swap_url", "markdown_citation"],
            "properties": {
                "extracted_url": {"type": "string", "description": "Cleaned canonical video or podcast URL extracted from input."},
                "platform": {"type": "string", "description": "Detected canonical video or podcast platform."},
                "open_url": {"type": "string", "description": "Direct Vidleaf `/open` handoff URL."},
                "summary_open_url": {"type": "string", "description": "Direct Vidleaf `/open?...&goal=summary` URL."},
                "domain_swap_url": {"type": ["string", "null"], "description": "Address-bar domain-swap URL when supported, else null."},
                "markdown_citation": {"type": "string", "description": "Ready-to-paste Markdown citation block."},
            },
        },
    },
]
