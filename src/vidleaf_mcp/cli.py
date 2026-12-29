"""Unified CLI and MCP stdio entrypoint for vidleaf-mcp."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .client import VidleafClient, VidleafError
from .server import McpStdioServer
from .urls import ALLOWED_GOALS, ALLOWED_LOCALES, build_open_url


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vidleaf-mcp",
        description=(
            "Vidleaf MCP Server & CLI — read timestamped transcripts across 14 video and podcast platforms "
            "(YouTube, Bilibili, TikTok, Vimeo, Facebook, Douyin, Xiaohongshu, X, Xiaoyuzhou, Ximalaya, "
            "Apple Podcasts, Podcast RSS, Toutiao/Xigua, and CCTV) or generate https://vidleaf.app/open links."
        ),
    )
    parser.add_argument("--version", action="version", version=f"vidleaf-mcp {__version__}")
    parser.add_argument("--stdio", action="store_true", help="Run MCP server over stdio (default when no subcommand is given).")
    parser.add_argument("--base-url", default=None, help="Override Vidleaf base URL (default: https://vidleaf.app).")

    sub = parser.add_subparsers(dest="command")

    sub.add_parser("serve", help="Run Model Context Protocol (MCP) server over stdio.")

    p_read = sub.add_parser("read", help="Fetch timestamped transcript for a public video URL.")
    p_read.add_argument("url", help="Video URL, Bilibili BV ID, or mobile share text.")
    p_read.add_argument("--lang", action="append", dest="langs", help="Preferred subtitle language (repeatable, max 3).")
    p_read.add_argument("--offset", type=int, default=0, help="Starting cue offset (default: 0).")
    p_read.add_argument("--limit", type=int, default=300, help="Max cues per page (1–500, default: 300).")
    p_read.add_argument(
        "--format",
        choices=["timestamped", "markdown", "srt", "plain", "json"],
        default="timestamped",
        help="Output format (default: timestamped).",
    )
    p_read.add_argument("--locale", choices=["", *ALLOWED_LOCALES], default="", help="Locale for Vidleaf open link.")

    p_search = sub.add_parser("search", help="Search keywords or exact phrases inside video captions.")
    p_search.add_argument("url", help="Video URL, Bilibili BV ID, or mobile share text.")
    p_search.add_argument("keywords", nargs="+", help="1–10 keywords or phrases to match.")
    p_search.add_argument("--lang", default="", help="Subtitle track language.")
    p_search.add_argument("--context", type=int, default=1, help="Context lines around each hit (0–3).")
    p_search.add_argument("--limit", type=int, default=25, help="Maximum hits (1–100).")
    p_search.add_argument("--locale", choices=["", *ALLOWED_LOCALES], default="", help="Locale for Vidleaf open link.")
    p_search.add_argument("--json", action="store_true", help="Emit full JSON output.")

    p_open = sub.add_parser("open", help="Build normalized https://vidleaf.app/open?... deep-reading link offline.")
    p_open.add_argument("url", help="Video URL or mobile share snippet.")
    p_open.add_argument("--goal", choices=list(ALLOWED_GOALS), default="transcript", help="Reader goal (transcript or summary).")
    p_open.add_argument("--locale", choices=["", *ALLOWED_LOCALES], default="", help="UI locale.")
    p_open.add_argument("--start", type=int, default=None, help="Optional start timestamp in seconds.")
    p_open.add_argument("--json", action="store_true", help="Emit full JSON output.")

    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    client = VidleafClient(base_url=args.base_url)

    if args.stdio or args.command in (None, "serve"):
        McpStdioServer(client=client).serve_forever()
        return 0

    try:
        if args.command == "open":
            res = build_open_url(
                args.url,
                goal=args.goal,
                locale=args.locale,
                start_seconds=args.start,
                base_url=client.base_url,
            )
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                print(res["open_url"])
            return 0

        if args.command == "read":
            fmt = "timestamped" if args.format == "json" else args.format
            res = client.read_transcript(
                args.url,
                langs=args.langs,
                offset=args.offset,
                limit=args.limit,
                output_format=fmt,
                locale=args.locale,
            )
            if args.format == "json":
                print(json.dumps(res, ensure_ascii=False, indent=2))
            elif res["status"] == "ok":
                print(res["formatted_transcript"])
            else:
                print(f"[{res['status']}] {res.get('message', '')}\nOpen in Vidleaf: {res['open_url']}", file=sys.stderr)
                return 2 if res["status"] == "asr_confirmation_required" else 1
            return 0

        if args.command == "search":
            res = client.search_transcript(
                args.url,
                args.keywords,
                lang=args.lang,
                context=args.context,
                limit=args.limit,
                locale=args.locale,
            )
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            elif res["status"] != "ok":
                print(f"[{res['status']}] {res.get('message', '')}\nOpen in Vidleaf: {res['open_url']}", file=sys.stderr)
                return 2 if res["status"] == "asr_confirmation_required" else 1
            else:
                print(f"Title: {res['title']} ({res['total_hits']} hits) — {res['open_url']}")
                for hit in res["hits"]:
                    print(f"[{hit['time']}] {hit['text']}")
            return 0
    except (ValueError, VidleafError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0
