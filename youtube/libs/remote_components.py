"""Shared helpers for yt-dlp's remote challenge-component opt-in.

Maps the user-facing ``--remote-components COMPONENT`` option into yt-dlp's
``remote_components`` param (an iterable of allowed component specs such as
``ejs:npm`` or ``ejs:github``). Solving YouTube's n-challenge (nsig) is now
required to obtain playable video/audio formats; yt-dlp only fetches/runs a
remote challenge solver when explicitly allowed here. Default is none, so no
remote code is downloaded unless the user opts in.
"""
from __future__ import annotations

import click

SUPPORTED_COMPONENTS = ("ejs:npm", "ejs:github")


def remote_components_opts(specs) -> dict:
    """Return yt-dlp options enabling the given remote challenge components."""
    if not specs:
        return {}
    return {"remote_components": list(specs)}


def remote_components_options(fn):
    """Reusable Click option for remote challenge components.

    Repeatable flag (use multiple times); exposed as ``remote_components``
    (a tuple of specs). yt-dlp fetches/runs the matching solver only when
    at least one spec is given.
    """
    fn = click.option(
        "--remote-components",
        "remote_components",
        multiple=True,
        metavar="COMPONENT",
        help=(
            "Permitir componentes remotos para resolver el n-challenge de "
            f"YouTube (uno de: {', '.join(SUPPORTED_COMPONENTS)}). "
            "Repetible. Por defecto: ninguno."
        ),
    )(fn)
    return fn


__all__ = ["SUPPORTED_COMPONENTS", "remote_components_opts", "remote_components_options"]