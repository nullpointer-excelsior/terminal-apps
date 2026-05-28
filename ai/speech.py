import math
import operator
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Annotated, TypedDict

import click
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from .libs.cli import userinput_argument, model_option
from .libs.llm import invoke_llm
from .libs.context import CLIContext

TTS_MODEL = "gpt-4o-mini-tts"
TTS_AUDIO_FORMAT = "mp3"
TTS_CHAR_LIMIT = 4096
MARKDOWN_CLEAN_MODEL = "gpt-4.1-mini"
TEXT_SPLITTER_MODEL = "gpt-4.1-mini"
TEXT_CHUNK_SEPARATOR = "---CHUNK---"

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


SPLIT_TEXT_PROMPT = """You are a text segmentation expert. Split the following text into exactly {num_chunks} parts.
Rules:
- Each part must be semantically coherent and self-contained
- Never cut in the middle of a sentence or idea
- Each part must be under {TTS_CHAR_LIMIT} characters
- Separate each part with the exact marker: ---CHUNK---
- Do not add numbering, preamble, or any explanation
- Return only the separated parts

Text:
{text}"""


class TextSplitState(TypedDict):
    text: str
    num_chunks: int
    chunks: list[str]


class SpeechPipelineState(TypedDict):
    text: str
    voice: str
    num_chunks: int
    chunks: list[str]
    audio_results: Annotated[list[tuple[int, bytes]], operator.add]
    sorted_audio: list[tuple[int, bytes]]


def calculate_chunks_needed(text: str) -> int:
    """Return the minimum number of chunks to fit text within TTS_CHAR_LIMIT."""
    return math.ceil(len(text) / TTS_CHAR_LIMIT)


def split_node(state: TextSplitState) -> dict:
    """LangGraph node that splits text into semantically coherent chunks using an LLM."""
    prompt = SPLIT_TEXT_PROMPT.format(
        num_chunks=state["num_chunks"],
        TTS_CHAR_LIMIT=TTS_CHAR_LIMIT,
        text=state["text"],
    )
    llm = ChatOpenAI(model=TEXT_SPLITTER_MODEL)
    response = llm.invoke(prompt)
    raw = response.content if hasattr(response, "content") else str(response)
    chunks = [chunk.strip() for chunk in raw.split(TEXT_CHUNK_SEPARATOR) if chunk.strip()]
    return {"chunks": chunks}


def run_split_text(text: str, num_chunks: int) -> list[str]:
    """Orchestrate the LangGraph split workflow and return the list of chunks."""
    workflow = StateGraph(TextSplitState)
    workflow.add_node("split_node", split_node)
    workflow.add_edge(START, "split_node")
    workflow.add_edge("split_node", END)
    graph = workflow.compile()
    result = graph.invoke({"text": text, "num_chunks": num_chunks, "chunks": []})
    return result["chunks"]


def map_to_synthesis(state: SpeechPipelineState) -> list[Send]:
    """Dispatch one Send per chunk to synthesize_node in parallel."""
    return [
        Send("synthesize_node", {"index": i, "chunk": chunk, "voice": state["voice"]})
        for i, chunk in enumerate(state["chunks"])
    ]


def synthesize_node(state: dict) -> dict:
    """Worker node: synthesize a single chunk and return (index, audio_bytes)."""
    audio_bytes: bytes = synthesize_speech(state["chunk"], voice=state["voice"])
    return {"audio_results": [(state["index"], audio_bytes)]}


def collect_audio_node(state: SpeechPipelineState) -> dict:
    """Fan-in node: sort all parallel audio results by index."""
    sorted_results = sorted(state["audio_results"], key=lambda x: x[0])
    return {"sorted_audio": sorted_results}


def build_speech_graph():
    """Build and compile the parallel TTS LangGraph."""
    graph = StateGraph(SpeechPipelineState)
    graph.add_node("split_node", split_node)
    graph.add_node("synthesize_node", synthesize_node)
    graph.add_node("collect_audio_node", collect_audio_node)
    graph.add_edge(START, "split_node")
    graph.add_conditional_edges("split_node", map_to_synthesis, ["synthesize_node"])
    graph.add_edge("synthesize_node", "collect_audio_node")
    graph.add_edge("collect_audio_node", END)
    return graph.compile()


def run_speech_pipeline(text: str, num_chunks: int, voice: str) -> dict:
    """Execute the full speech pipeline and return sorted audio_results."""
    graph = build_speech_graph()
    initial_state: SpeechPipelineState = {
        "text": text,
        "voice": voice,
        "num_chunks": num_chunks,
        "chunks": [],
        "audio_results": [],
        "sorted_audio": [],
    }
    return graph.invoke(initial_state)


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

    if len(text) > TTS_CHAR_LIMIT:
        num_chunks = calculate_chunks_needed(text)
        context.info(f"Text exceeds {TTS_CHAR_LIMIT} chars. Splitting into {num_chunks} parts...", fg="yellow")
        result = run_speech_pipeline(text, num_chunks, voice)
        for i, (_, audio_bytes) in enumerate(result["sorted_audio"], start=1):
            context.info(f"Playing part {i}/{len(result['sorted_audio'])}...", fg="cyan")
            play_audio(audio_bytes)
    else:
        audio_bytes = synthesize_speech(text, voice=voice)
        play_audio(audio_bytes)
