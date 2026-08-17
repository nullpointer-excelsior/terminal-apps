"""YouTube video/audio download command.

Ports ``artifacts/download.py`` to a Click command with rich-based progress
and max-quality audio output (``preferredquality="0"``).
"""
from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)

from .libs.cookies import cookies_opts, cookies_options
from .libs.remote_components import remote_components_opts, remote_components_options


DEFAULT_FORMAT = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
DEFAULT_OUTPUT_DIR = "downloads"

console = Console()


def build_ydl_opts(format_spec: str, output_dir: str, audio_only: bool, playlist_items=None, cookies_browser: str | None = None, cookies_file: str | None = None, remote_components=()) -> dict:
    """Build yt-dlp options dictionary.

    ``audio_only=True`` triggers the FFmpegExtractAudio post-processor with
    ``preferredquality="0"`` to honor the "máxima calidad" requirement.
    """
    opts = {
        "outtmpl": str(Path(output_dir) / "%(title)s.%(ext)s"),
        "format": format_spec,
        "progress_hooks": [_progress_hook],
        "noplaylist": True,
    }
    if playlist_items is not None:
        opts["playlist_items"] = playlist_items
    if audio_only:
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "0",
        }]
    opts.update(cookies_opts(cookies_browser, cookies_file))
    opts.update(remote_components_opts(remote_components))
    return opts


def _progress_hook(d: dict) -> None:
    """Rich-based progress hook used by yt-dlp."""
    progress = _active_progress
    task_id = _active_task_id
    status = d.get("status")
    if status == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        downloaded = d.get("downloaded_bytes") or 0
        if progress is not None and task_id is not None:
            if total:
                progress.update(task_id, total=total, completed=downloaded)
            else:
                progress.update(task_id, completed=downloaded)
        else:
            percent = (d.get("_percent_str") or "N/A").strip()
            speed = (d.get("_speed_str") or "N/A").strip()
            eta = (d.get("_eta_str") or "N/A").strip()
            console.print(
                f"Downloading: {percent} | Speed: {speed} | ETA: {eta}",
                end="\r",
                highlight=False,
            )
    elif status == "finished":
        size = (d.get("_total_bytes_str") or "N/A").strip()
        if progress is not None and task_id is not None:
            progress.update(task_id, completed=d.get("total_bytes") or 100)
            progress.stop()
        else:
            console.print(f"\nDone downloading. File size: {size}")


_active_progress: Progress | None = None
_active_task_id: int | None = None


def _make_progress() -> Progress:
    return Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        transient=True,
    )


def download(url: str, format_spec: str, output_dir: str, audio_only: bool, cookies_browser: str | None = None, cookies_file: str | None = None, remote_components=()) -> None:
    """Download a video or audio from a YouTube URL."""
    from yt_dlp import YoutubeDL  # local import: lets tests patch yt_dlp.YoutubeDL

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    opts = build_ydl_opts(format_spec, output_dir, audio_only, None, cookies_browser, cookies_file, remote_components)

    info: dict = {}
    with _make_progress() as progress:
        global _active_progress, _active_task_id
        task_id = progress.add_task("Downloading", total=100)
        _active_progress = progress
        _active_task_id = task_id
        try:
            with YoutubeDL(opts) as ydl:
                extracted = ydl.extract_info(url, download=True)
                if isinstance(extracted, dict):
                    info = extracted
        finally:
            _active_progress = None
            _active_task_id = None

    title = info.get("title", "Unknown")
    prepared: str = ""
    if info:
        with YoutubeDL(opts) as ydl:
            prepared = ydl.prepare_filename(info)  # type: ignore[arg-type]
    if audio_only and prepared:
        filename = str(Path(prepared).with_suffix(".mp3"))
    else:
        filename = prepared
    console.print(f"\nTitle: {title}")
    console.print(f"Saved to: {filename}")


@click.command(help="Descarga un video o audio desde YouTube")
@click.argument("url")
@click.option(
    "-f", "--format",
    "format_spec",
    default=DEFAULT_FORMAT,
    show_default=True,
    help="Selector de formato de yt-dlp",
)
@click.option(
    "-o", "--output",
    "output_dir",
    default=DEFAULT_OUTPUT_DIR,
    show_default=True,
    help="Directorio de salida",
)
@click.option(
    "-a", "--audio-only",
    is_flag=True,
    help="Descargar solo audio en MP3 a maxima calidad",
)
@cookies_options
@remote_components_options
def download_cmd(url: str, format_spec: str, output_dir: str, audio_only: bool, cookies_browser: str | None, cookies_file: str | None, remote_components: tuple[str, ...]) -> None:
    from yt_dlp.utils import DownloadError  # local import: keeps tests patchable

    try:
        download(url, format_spec, output_dir, audio_only, cookies_browser, cookies_file, remote_components)
    except DownloadError as e:
        console.print(f"\nError: {e}", style="red")
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\nDescarga cancelada.")
        sys.exit(130)


if __name__ == "__main__":
    download_cmd()
