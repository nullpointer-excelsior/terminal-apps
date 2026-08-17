"""YouTube playlist download command.

Reuses ``build_ydl_opts`` from :mod:`youtube.download` and overrides
``noplaylist=False`` so that yt-dlp iterates through playlist entries.
Per-item progress is rendered through ``rich.progress``.
"""
from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.progress import Progress

from .download import DEFAULT_FORMAT, DEFAULT_OUTPUT_DIR, build_ydl_opts
from .libs.cookies import cookies_options
from .libs.remote_components import remote_components_options


console = Console()


def build_playlist_opts(format_spec: str, output_dir: str, audio_only: bool, limit: int | None, cookies_browser: str | None = None, cookies_file: str | None = None, remote_components=()) -> dict:
    """Reuse :func:`build_ydl_opts` and tweak for playlist iteration."""
    opts = build_ydl_opts(format_spec, output_dir, audio_only, None, cookies_browser, cookies_file, remote_components)
    opts["noplaylist"] = False
    if limit is not None:
        opts["playlistend"] = limit
    return opts


def _playlist_progress_hook(d: dict) -> None:
    """Progress hook for playlist downloads - renders per-item rich progress."""
    status = d.get("status")
    info = d.get("info_dict") or {}
    index = info.get("playlist_index")
    count = info.get("playlist_count") or "?"
    progress = _active_progress
    task_id = _active_task_id
    index_key = (index, count)

    if status == "downloading":
        if progress is not None and task_id is not None:
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes") or 0
            if total:
                progress.update(task_id, total=total, completed=downloaded)
            else:
                progress.update(task_id, completed=downloaded)
        else:
            console.print(
                f"[{index}/{count}] Downloading...",
                end="\r",
                highlight=False,
            )
    elif status == "finished":
        if progress is not None and task_id is not None:
            progress.update(task_id, completed=d.get("total_bytes") or 100)
            progress.stop()
        else:
            console.print(f"\nDone: [{index}/{count}]")


# Track which (index, count) tuple the active task represents
_active_progress: Progress | None = None
_active_task_id: int | None = None
_active_index_key: tuple | None = None


def _make_progress() -> Progress:
    return Progress(transient=True)


def download_playlist(url: str, format_spec: str, output_dir: str, audio_only: bool, limit: int | None, cookies_browser: str | None = None, cookies_file: str | None = None, remote_components=()) -> None:
    """Download a playlist from YouTube."""
    from yt_dlp import YoutubeDL  # local import: lets tests patch yt_dlp.YoutubeDL

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    opts = build_playlist_opts(format_spec, output_dir, audio_only, limit, cookies_browser, cookies_file, remote_components)
    opts["progress_hooks"] = [_playlist_progress_hook]

    with _make_progress() as progress:
        global _active_progress, _active_task_id, _active_index_key
        first_task_id = progress.add_task("Playlist", total=100)
        _active_progress = progress
        _active_task_id = first_task_id
        _active_index_key = (None, None)
        try:
            with YoutubeDL(opts) as ydl:
                ydl.download([url])
        finally:
            _active_progress = None
            _active_task_id = None
            _active_index_key = None

    console.print("\nPlaylist download complete.")


@click.command(help="Descarga una lista de reproduccion de YouTube")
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
@click.option(
    "-l", "--limit",
    type=click.IntRange(min=1),
    default=None,
    help="Limitar al primer N videos de la playlist",
)
@cookies_options
@remote_components_options
def playlist_cmd(url: str, format_spec: str, output_dir: str, audio_only: bool, limit: int | None, cookies_browser: str | None, cookies_file: str | None, remote_components: tuple[str, ...]) -> None:
    from yt_dlp.utils import DownloadError  # local import: keeps tests patchable

    try:
        download_playlist(url, format_spec, output_dir, audio_only, limit, cookies_browser, cookies_file, remote_components)
    except DownloadError as e:
        console.print(f"\nError: {e}", style="red")
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\nDescarga cancelada.")
        sys.exit(130)


if __name__ == "__main__":
    playlist_cmd()
