import os
import subprocess
import tempfile
from pathlib import Path

import click

from .libs.cli import userinput_argument, model_option
from .libs.llm import invoke_llm
from .libs.context import CLIContext

TTS_MODEL = "gpt-4o-mini-tts"
TTS_AUDIO_FORMAT = "mp3"
TTS_CHAR_LIMIT = 4096
MARKDOWN_CLEAN_MODEL = "gpt-4.1-mini"

VALID_VOICES = ["alloy", "ash", "ballad", "cedar", "coral", "echo", "fable", "marin", "nova", "onyx", "sage", "shimmer", "verse"]
DEFAULT_VOICE = "marin"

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


def synthesize_speech(text: str, voice: str) -> bytes:
    """Call the OpenAI TTS API and return audio bytes.

    This function is the single integration point for TTS. To add a new
    provider, replace the implementation here without touching command logic.
    """
    from openai import OpenAI

    client = OpenAI()
    response = client.audio.speech.create(
        model=TTS_MODEL,
        voice=voice,  # type: ignore[arg-type]
        input=text,
    )
    return response.content


def play_audio(audio_bytes: bytes) -> None:
    """Write audio bytes to a temp file and play it, then delete the file."""
    with tempfile.NamedTemporaryFile(suffix=f".{TTS_AUDIO_FORMAT}", delete=False) as tmp:
        tmp_path = tmp.name
        tmp.write(audio_bytes)

    try:
        if os.path.exists("/usr/bin/afplay"):
            subprocess.run(["afplay", tmp_path], check=True)
        elif os.path.exists("/usr/bin/aplay"):
            subprocess.run(["aplay", tmp_path], check=True)
        else:
            raise RuntimeError(
                "No supported audio player found. Install 'afplay' (macOS) or 'aplay' (Linux)."
            )
    finally:
        os.unlink(tmp_path)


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
@click.option("--language", "-l", type=click.Choice(list(ISO_639_1_LANGUAGES.keys())), default="es", show_default=True, help="Output language ISO 639-1 code (e.g. es, en, fr)")
def speech(ctx, userinput: str, model: str, voice: str, summarize: bool, language: str) -> None:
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

    text = run_translate(text, language=ISO_639_1_LANGUAGES[language], model=model, context=context)

    if len(text) > TTS_CHAR_LIMIT:
        raise click.UsageError(
            f"Input text exceeds the {TTS_CHAR_LIMIT}-character limit for TTS synthesis "
            f"({len(text)} characters). Consider using --summarize to shorten it first."
        )

    context.info("Synthesizing speech...", fg="cyan")
    audio_bytes = synthesize_speech(text, voice=voice)
    play_audio(audio_bytes)
