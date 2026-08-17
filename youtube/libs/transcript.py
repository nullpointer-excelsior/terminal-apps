"""Helpers for transcript extraction and URL/video-id conversion.

Pure functions live here so they can be tested without contacting YouTube.
"""
from __future__ import annotations

import re
from pathlib import Path

from .cookies import cookies_opts
from .remote_components import remote_components_opts


VIDEO_ID_PATTERN = re.compile(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})")


def extract_video_id(url: str) -> str:
    """Extract the 11-char YouTube video id from a ``watch?v=``,
    ``youtu.be/``, or ``shorts/`` URL.
    """
    match = VIDEO_ID_PATTERN.search(url)
    if not match:
        raise ValueError(f"Could not extract video id from URL: {url}")
    return match.group(1)


def fetch_transcript(video_id: str, languages: list[str]):
    """Fetch the transcript for ``video_id`` via ``youtube-transcript-api``.

    Returns the list of snippet dicts (with ``text``, ``start``, ``duration``).
    """
    from youtube_transcript_api import YouTubeTranscriptApi  # local import: tests patch

    api = YouTubeTranscriptApi()
    return api.fetch(video_id, languages=languages)


def flatten_transcript(entries) -> str:
    """Flatten transcript snippets into a plain-text paragraph string.

    Snippets may be plain dicts or ``FetchedTranscriptSnippet`` objects; both
    expose ``.text`` (or ``["text"]``), so we use ``getattr`` with a dict
    fallback.
    """
    lines: list[str] = []
    for entry in entries or []:
        text = getattr(entry, "text", None)
        if text is None and isinstance(entry, dict):
            text = entry.get("text", "")
        if text:
            lines.append(text.strip())
    return "\n".join(lines)


def write_transcript(text: str, output_path: str | None) -> str:
    """Persist transcript text. Returns the chosen path or an empty string."""
    if output_path is None:
        return ""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return str(path)


_VTT_TIMESTAMP = re.compile(r"^\d{2}:\d{2}:\d{2}\.\d{3}\s+-->\s+\d{2}:\d{2}:\d{2}\.\d{3}.*$")
_SRT_TIMESTAMP = re.compile(r"^\d{2}:\d{2}:\d{2},\d{3}\s+-->\s+\d{2}:\d{2}:\d{2},\d{3}.*$")
_TAG = re.compile(r"<[^>]+>")


def parse_cue_file(text: str) -> str:
    """Extract spoken lines from a WebVTT or SRT cue block."""
    out: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.upper() == "WEBVTT":
            continue
        if _VTT_TIMESTAMP.match(line) or _SRT_TIMESTAMP.match(line):
            continue
        if line.isdigit():
            continue
        line = _TAG.sub("", line)
        if line:
            out.append(line)
    return "\n".join(out)


def fetch_auto_subs(video_id: str, languages: list[str], output_dir: str, cookies_browser: str | None = None, cookies_file: str | None = None, remote_components=()) -> str | None:
    """Try to download auto-generated subtitles via yt-dlp.

    Returns the parsed plain text or ``None`` if no caption file was produced.
    """
    from yt_dlp import YoutubeDL  # local import keeps tests fast

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    opts = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": languages,
        "outtmpl": str(Path(output_dir) / f"{video_id}.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
    }
    opts.update(cookies_opts(cookies_browser, cookies_file))
    opts.update(remote_components_opts(remote_components))
    with YoutubeDL(opts) as ydl:
        ydl.download([f"https://www.youtube.com/watch?v={video_id}"])

    candidates: list[Path] = []
    for ext in (".vtt", ".srt"):
        candidates.extend(Path(output_dir).glob(f"{video_id}*{ext}"))

    for path in sorted(candidates):
        return parse_cue_file(path.read_text(encoding="utf-8", errors="replace"))
    return None


def is_unavailable(exc: BaseException) -> bool:
    """Return True if the exception means the transcript is unavailable."""
    from youtube_transcript_api._errors import (  # local import: tests patch
        NoTranscriptFound,
        TranscriptsDisabled,
    )

    return isinstance(exc, (NoTranscriptFound, TranscriptsDisabled))


__all__ = [
    "VIDEO_ID_PATTERN",
    "extract_video_id",
    "fetch_transcript",
    "flatten_transcript",
    "write_transcript",
    "parse_cue_file",
    "fetch_auto_subs",
    "is_unavailable",
]
