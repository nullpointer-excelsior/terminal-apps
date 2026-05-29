import os
from pathlib import Path

import click

from .libs.cli import model_option, userinput_argument
from .libs.context import CLIContext
from .libs.tts import (
    DEFAULT_VOICE,
    ISO_639_1_LANGUAGES,
    VALID_VOICES,
    speak_text,
)


@click.command(help="Convert text to speech and play it")
@click.pass_context
@userinput_argument()
@model_option()
@click.option("--voice", "-v", type=click.Choice(VALID_VOICES), default=DEFAULT_VOICE, help="TTS voice")
@click.option("--summarize", "-s", is_flag=True, help="Summarize text before TTS")
@click.option(
    "--language",
    "-l",
    type=click.Choice(list(ISO_639_1_LANGUAGES.keys())),
    default=None,
    help="Output language ISO 639-1 code (e.g. es, en, fr). If omitted, no translation is performed.",
)
def speech(ctx, userinput: str, model: str, voice: str, summarize: bool, language: str | None) -> None:
    context: CLIContext = ctx.obj["context"]
    is_markdown = False

    if os.path.isfile(userinput):
        text = Path(userinput).read_text()
        if Path(userinput).suffix.lower() == ".md":
            is_markdown = True
    else:
        text = userinput

    if not text.strip():
        raise click.BadArgumentUsage("Input text cannot be empty.")

    target_language = ISO_639_1_LANGUAGES[language] if language else None

    options = {
        "summarize": summarize,
        "language": target_language,
        "is_markdown": is_markdown,
    }

    speak_text(text, voice=voice, context=context, options=options)
