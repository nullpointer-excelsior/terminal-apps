"""Shared helpers for the metadata command: thumbnail picking."""
from __future__ import annotations

from pathlib import Path

import urllib.request


def pick_best_thumbnail(thumbnails, fallback_url: str | None) -> str | None:
    """Return the URL of the highest-resolution thumbnail.

    Falls back to ``fallback_url`` when ``thumbnails`` is empty or none of the
    entries report both a width and a height (i.e. every ``width*height`` is
    zero).
    """
    best_url: str | None = None
    best_area = 0
    for thumb in thumbnails or []:
        width = thumb.get("width") or 0
        height = thumb.get("height") or 0
        area = width * height
        if area > best_area:
            best_area = area
            best_url = thumb.get("url")
    return best_url or fallback_url


def download_thumbnail(url: str, output_dir: str, video_id: str) -> str:
    """Download ``url`` into ``output_dir/<video_id>.jpg`` via stdlib urllib."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    target = Path(output_dir) / f"{video_id}.jpg"
    urllib.request.urlretrieve(url, str(target))
    return str(target)


__all__ = ["pick_best_thumbnail", "download_thumbnail"]
