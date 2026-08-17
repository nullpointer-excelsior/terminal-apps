"""Video metadata + best-thumbnail command."""
from __future__ import annotations

import sys

import click
from rich.console import Console

from .libs.cookies import cookies_opts, cookies_options
from .libs.metadata import download_thumbnail, pick_best_thumbnail
from .libs.remote_components import remote_components_opts, remote_components_options


DEFAULT_OUTPUT_DIR = "downloads"

console = Console()


def fetch_metadata(url: str, output_dir: str, cookies_browser: str | None = None, cookies_file: str | None = None, remote_components=()) -> dict:
    """Fetch video info (no download) and save the best thumbnail."""
    from yt_dlp import YoutubeDL  # local import: lets tests patch yt_dlp.YoutubeDL

    opts = {"quiet": True, "noplaylist": True}
    opts.update(cookies_opts(cookies_browser, cookies_file))
    opts.update(remote_components_opts(remote_components))
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False) or {}

    channel = info.get("channel") or info.get("uploader") or "Unknown"
    title = info.get("title") or "Unknown"
    description = info.get("description") or ""

    video_id = info.get("id") or "unknown"
    best_url = pick_best_thumbnail(info.get("thumbnails"), info.get("thumbnail"))

    console.print(f"Channel: {channel}")
    console.print(f"Title: {title}")
    console.print("Description:")
    console.print(description)

    thumb_path = None
    if best_url:
        try:
            thumb_path = download_thumbnail(best_url, output_dir, video_id)
            console.print(f"\nThumbnail saved to: {thumb_path}")
        except Exception as e:
            console.print(f"\nThumbnail download failed: {e}", style="yellow")

    info["_thumbnail_path"] = thumb_path
    return info


@click.command(help="Muestra metadatos de un video y descarga la mejor miniatura")
@click.argument("url")
@click.option(
    "-o", "--output",
    "output_dir",
    default=DEFAULT_OUTPUT_DIR,
    show_default=True,
    help="Directorio donde guardar la miniatura",
)
@cookies_options
@remote_components_options
def metadata_cmd(url: str, output_dir: str, cookies_browser: str | None, cookies_file: str | None, remote_components: tuple[str, ...]) -> None:
    from yt_dlp.utils import DownloadError  # local import: keeps tests patchable

    try:
        fetch_metadata(url, output_dir, cookies_browser, cookies_file, remote_components)
    except DownloadError as e:
        console.print(f"\nError: {e}", style="red")
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\nCancelado.")
        sys.exit(130)


if __name__ == "__main__":
    metadata_cmd()
