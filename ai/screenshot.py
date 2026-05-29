import os
import click
import base64
import pyperclip
from pathlib import Path
from .libs.cli import copy_option, get_context_options
from .libs.llm import invoke_llm_stream
from .libs.tts import VALID_VOICES, DEFAULT_VOICE, speak_text
import tempfile
from datetime import datetime

PROMPT_TRANSCRIBE = "Transcribe the text from the provided image in plain text."
PROMPT_EXPLAIN = "Explain what is in the image"
PROMPT_TRANSLATE = (
    "Translate the following text to Spanish if the content is in English, "
    "and if it is in Spanish, translate it to English."
)


def capture_screen(filename):
    os.system(f"screencapture -i {filename}")


def png_to_base64(file_path):
    with open(file_path, 'rb') as image_file:
        image_data = image_file.read()
        base64_encoded = base64.b64encode(image_data)
        return base64_encoded.decode('utf-8')


def generate_temp_capture():
    temp_dir = tempfile.gettempdir()
    filename = datetime.now().strftime("%Y-%m-%d_%H%M%S") + "_capture.png"
    return os.path.join(temp_dir, filename)


def _capture_and_encode(context):
    """Captures the screen and returns the base64-encoded image, or None if aborted."""
    filename = generate_temp_capture()
    capture_screen(filename)

    if not Path(filename).exists():
        context.info("Capture aborted", fg='yellow')
        return None

    return png_to_base64(filename)


def _run_query(ctx, query, copy):
    """Runs the LLM query with the captured image and handles copy."""
    context = ctx.obj['context']

    b64 = _capture_and_encode(context)
    if b64 is None:
        return

    context.info(f"Processing image with {context.model}...", fg="cyan")

    content = [
        {"type": "text", "text": query},
        {
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
        },
    ]

    stream = invoke_llm_stream(prompt=content, model=context.model)
    response = context.strategy.display_stream(stream)

    if copy and response:
        pyperclip.copy(response)

    return response


@click.group(invoke_without_command=True, help='AI-integrated screen capture')
@click.pass_context
@copy_option()
def screenshot(ctx, copy):
    if ctx.invoked_subcommand is None:
        _run_query(ctx, PROMPT_TRANSCRIBE, copy)


@screenshot.command(help='Read the screenshot response aloud')
@click.option('-v', '--voice', type=click.Choice(VALID_VOICES), default=DEFAULT_VOICE, help="TTS voice")
@click.pass_context
@copy_option()
def speech(ctx, voice, copy):
    context = ctx.obj['context']

    response = _run_query(ctx, PROMPT_TRANSCRIBE, copy)

    if response:
        context.info("Synthesizing speech...", fg="cyan")
        speak_text(response, voice=voice, context=context)


@screenshot.command(help='Translate text found in the screenshot')
@click.pass_context
@copy_option()
def translate(ctx, copy):
    _run_query(ctx, PROMPT_TRANSLATE, copy)


@screenshot.command(help='Explain the content of the screenshot')
@click.pass_context
@copy_option()
def explain(ctx, copy):
    _run_query(ctx, PROMPT_EXPLAIN, copy)


@screenshot.command(help='Run a custom prompt against the screenshot')
@click.argument('text')
@click.pass_context
@copy_option()
def prompt(ctx, text, copy):
    _run_query(ctx, text, copy)



