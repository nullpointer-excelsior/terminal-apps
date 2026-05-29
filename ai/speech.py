import os
from pathlib import Path

import click

from .libs.cli import userinput_argument, model_option
from .libs.llm import invoke_llm
from .libs.context import CLIContext
from .libs.tts import (
    VALID_VOICES,
    DEFAULT_VOICE,
    speak_text,
)

MARKDOWN_CLEAN_MODEL = "gpt-4.1-mini"

ISO_639_1_LANGUAGES: dict[str, str] = {
    "af": "Afrikaans",
    "ar": "Arabic",
    "bn": "Bengali",
    "cs": "Czech",
    "da": "Danish",
    "de": "German",
    "el": "Greek",
    "en": "English",
    "es": "Spanish",
    "fa": "Persian",
    "fi": "Finnish",
    "fr": "French",
    "gu": "Gujarati",
    "he": "Hebrew",
    "hi": "Hindi",
    "hu": "Hungarian",
    "id": "Indonesian",
    "it": "Italian",
    "ja": "Japanese",
    "ko": "Korean",
    "mr": "Marathi",
    "nl": "Dutch",
    "no": "Norwegian",
    "pl": "Polish",
    "pt": "Portuguese",
    "ro": "Romanian",
    "ru": "Russian",
    "sv": "Swedish",
    "sw": "Swahili",
    "ta": "Tamil",
    "te": "Telugu",
    "th": "Thai",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "ur": "Urdu",
    "vi": "Vietnamese",
    "zh": "Chinese",
}

SUMMARIZE_PROMPT = """
Summarize the following text concisely, preserving the key information.
Return only the summary, without any preamble or explanation.

Text:
{text}
"""

TRANSLATE_PROMPT = """
Translate the following text to {language}.
Return only the translated text, without any preamble or explanation.

Text:
{text}
"""

CLEAN_MARKDOWN_PROMPT = """
Convert the following markdown document into clean, natural spoken text suitable for text-to-speech narration.
Rules:
- Remove all markdown syntax (headers #, bold **, italic _, code blocks, bullet points, horizontal rules, etc.)
- Convert lists into flowing sentences or paragraphs
- Expand inline code or code blocks with a brief verbal description when relevant, or omit them if they are purely technical noise
- Preserve the logical structure and meaning of the content
- Do not add commentary, preamble, or conclusions
- Return only the cleaned plain text

Markdown:
{text}
"""


def run_summarize(text: str, model: str, context: CLIContext) -> str:
    """Summarize text using the LLM and return the result."""
    context.info("Summarizing text...", fg="cyan")
    prompt = SUMMARIZE_PROMPT.format(text=text)
    return invoke_llm(prompt, model=model)


def run_translate(text: str, language: str, model: str, context: CLIContext) -> str:
    """Translate text to the target language using the LLM and return the result."""
    context.info(f"Translating text to {language}...", fg="cyan")
    prompt = TRANSLATE_PROMPT.format(language=language, text=text)
    return invoke_llm(prompt, model=model)


def run_clean_markdown(text: str, context: CLIContext) -> str:
    """Strip markdown syntax and convert to natural spoken text using the LLM."""
    context.info("Cleaning markdown for speech...", fg="cyan")
    prompt = CLEAN_MARKDOWN_PROMPT.format(text=text)
    return invoke_llm(prompt, model=MARKDOWN_CLEAN_MODEL)


@click.command(help="Convert text to speech and play it")
@click.pass_context
@userinput_argument()
@model_option()
@click.option("--voice", "-v", type=click.Choice(VALID_VOICES), default=DEFAULT_VOICE, help="TTS voice")
@click.option("--summarize", "-s", is_flag=True, help="Summarize text before TTS")
@click.option("--language", "-l", type=click.Choice(list(ISO_639_1_LANGUAGES.keys())), default=None, help="Output language ISO 639-1 code (e.g. es, en, fr). If omitted, no translation is performed.")
def speech(ctx, userinput: str, model: str, voice: str, summarize: bool, language: str | None) -> None:
    context: CLIContext = ctx.obj["context"]

    if os.path.isfile(userinput):
        text = Path(userinput).read_text()
        if Path(userinput).suffix.lower() == ".md":
            text = run_clean_markdown(text, context=context)
    else:
        text = userinput

    if not text.strip():
        raise click.BadArgumentUsage("Input text cannot be empty.")

    if summarize:
        text = run_summarize(text, model=model, context=context)

    if language is not None:
        text = run_translate(text, language=ISO_639_1_LANGUAGES[language], model=model, context=context)

    speak_text(text, voice=voice, context=context)
