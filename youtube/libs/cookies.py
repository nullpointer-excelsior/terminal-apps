"""Shared cookie-authentication helpers for yt-dlp options.

Exposes a pure helper that maps the user-facing cookies options
(``--cookies-from-browser`` and ``--cookies``) into the corresponding
yt-dlp option keys, plus a reusable Click decorator that attaches those
options to a command. Used to work around YouTube's "Sign in to confirm
you're not a bot" challenge (HTTP 429).
"""
from __future__ import annotations

import click


def cookies_opts(browser: str | None, cookiefile: str | None) -> dict:
    """Return yt-dlp options enabling cookie-based authentication.

    ``browser`` maps to ``cookiesfrombrowser`` as a ``(browser,)`` tuple so
    yt-dlp reads cookies from that browser's cookie store. ``cookiefile``
    maps to ``cookiefile`` for a Netscape-format cookies.txt file. Both may
    be combined; neither set returns an empty dict (no opts added).
    """
    opts: dict = {}
    if browser:
        opts["cookiesfrombrowser"] = (browser,)
    if cookiefile:
        opts["cookiefile"] = cookiefile
    return opts


def cookies_options(fn):
    """Reusable Click options for cookie-based authentication.

    Attaches ``--cookies-from-browser BROWSER`` and ``--cookies FILE`` to a
    command, exposing them as the ``cookies_browser`` and ``cookies_file``
    keyword arguments. Apply below ``@click.command`` / other options.
    """
    fn = click.option(
        "--cookies-from-browser",
        "cookies_browser",
        default=None,
        metavar="BROWSER",
        help="Cargar cookies desde BROWSER (chrome, firefox, edge, safari...).",
    )(fn)
    fn = click.option(
        "--cookies",
        "cookies_file",
        default=None,
        metavar="FILE",
        help="Archivo de cookies en formato Netscape (cookies.txt).",
    )(fn)
    return fn


__all__ = ["cookies_opts", "cookies_options"]