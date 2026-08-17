"""Transcript retrieval command.

Uses :mod:`youtube-transcript-api` first, falling back to yt-dlp's
auto-generated subtitles when no captions are exposed via the API.
"""
from __future__ import annotations

import sys

import click
from rich.console import Console

from .libs.cookies import cookies_options
from .libs.remote_components import remote_components_options
from .libs.transcript import (
    extract_video_id,
    fetch_auto_subs,
    fetch_transcript,
    flatten_transcript,
    is_unavailable,
    write_transcript,
)


DEFAULT_LANG = "en"
DEFAULT_OUTPUT_DIR = "downloads"

console = Console()


def fetch(url: str, languages: list[str], output_dir: str | None, output_file: str | None, cookies_browser: str | None = None, cookies_file: str | None = None, remote_components=()) -> str:
    """Top-level transcript flow with auto-sub fallback. Returns the text."""
    video_id = extract_video_id(url)
    try:
        entries = fetch_transcript(video_id, languages)
        text = flatten_transcript(entries)
    except Exception as exc:
        if not is_unavailable(exc):
            raise
        fallback_dir = output_dir or DEFAULT_OUTPUT_DIR
        text = fetch_auto_subs(video_id, languages, fallback_dir, cookies_browser, cookies_file, remote_components) or ""

    if not text:
        console.print("[red]No transcript available for this video.[/red]")
        sys.exit(1)

    if output_file is not None:
        path = write_transcript(text, output_file)
        console.print(f"[green]Transcript saved to:[/green] {path}")
    else:
        console.print(text)

    return text


@click.command(help="Obtiene la transcripcion de un video de YouTube")
@click.argument("url")
@click.option(
    "-l", "--lang",
    "languages",
    default=DEFAULT_LANG,
    show_default=True,
    help="Codigo de idioma (o lista separada por comas, ej. 'en,es')",
)
@click.option(
    "-o", "--output",
    "output_file",
    default=None,
    help="Ruta del archivo de salida; si se omite imprime a stdout",
)
@cookies_options
@remote_components_options
def transcript_cmd(url: str, languages: str, output_file: str | None, cookies_browser: str | None, cookies_file: str | None, remote_components: tuple[str, ...]) -> None:
    lang_list = [lang.strip() for lang in languages.split(",") if lang.strip()]
    fetch(url, lang_list, DEFAULT_OUTPUT_DIR, output_file, cookies_browser, cookies_file, remote_components)


if __name__ == "__main__":
    transcript_cmd()
