import math
import operator
import os
import subprocess
import tempfile
from typing import Annotated, Optional, TypedDict

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from pydantic import BaseModel, Field

TTS_MODEL = "gpt-4o-mini-tts"
TTS_AUDIO_FORMAT = "mp3"
TTS_CHAR_LIMIT = 4000
TEXT_SPLITTER_MODEL = "gpt-4.1-mini"

VALID_VOICES = ["alloy", "ash", "ballad", "cedar", "coral", "echo", "fable", "marin", "nova", "onyx", "sage", "shimmer", "verse"]
DEFAULT_VOICE = "marin"
VOICE_INSTRUCTIONS = "Speak in a cheerful, very sensual, friendly and positive tone."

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


class TextChunks(BaseModel):
    """The processed text divided into coherent chunks."""

    chunks: list[str] = Field(
        description="List of text chunks. Each chunk must be semantically coherent and strictly under the character limit."
    )


class TTSOptions(TypedDict, total=False):
    summarize: bool
    language: Optional[str]
    is_markdown: bool


class SpeechPipelineState(TypedDict):
    text: str
    voice: str
    options: TTSOptions
    chunks: list[str]
    audio_results: Annotated[list[tuple[int, bytes]], operator.add]
    sorted_audio: list[tuple[int, bytes]]


def calculate_chunks_needed(text: str) -> int:
    """Return the minimum number of chunks to fit text within TTS_CHAR_LIMIT."""
    return math.ceil(len(text) / TTS_CHAR_LIMIT)


def prepare_node(state: SpeechPipelineState) -> dict:
    """LangGraph node that processes, translates, summarizes and splits text in a single LLM call."""
    text = state["text"]
    options = state.get("options", {})

    needs_llm = (
        options.get("summarize")
        or options.get("language")
        or options.get("is_markdown")
        or len(text) > TTS_CHAR_LIMIT
    )

    if not needs_llm:
        return {"chunks": [text.strip()]}

    # Build dynamic instructions
    system_instructions = [
        "You are an expert text processor for Text-To-Speech (TTS) systems.",
        f"Your ultimate goal is to return a list of text chunks where EACH chunk is strictly under {TTS_CHAR_LIMIT} characters.",
    ]

    if options.get("is_markdown"):
        system_instructions.append(
            "- The input is Markdown. Remove all syntax (headers, bold, etc.) and convert lists into flowing sentences."
        )

    if options.get("summarize"):
        system_instructions.append("- Summarize the input text concisely, preserving key information.")

    if options.get("language"):
        language = options.get("language")
        system_instructions.append(f"- Translate the final processed text into {language}.")

    system_instructions.append("- Never cut in the middle of a sentence or idea.")
    system_instructions.append("- Do not add any preamble, numbering, or explanations.")
    system_instructions.append("- Eeach part must be clean, natural spoken text suitable for text-to-speech narration.")

    system_prompt = "\n".join(system_instructions)

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("human", "Text to process:\n{text}"),
        ]
    )

    llm = ChatOpenAI(model=TEXT_SPLITTER_MODEL).with_structured_output(TextChunks)
    p = prompt.format_messages(text=text)
    result = llm.invoke(prompt.format_messages(text=text))

    return {"chunks": result.chunks}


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
    graph.add_node("prepare_node", prepare_node)
    graph.add_node("synthesize_node", synthesize_node)
    graph.add_node("collect_audio_node", collect_audio_node)
    graph.add_edge(START, "prepare_node")
    graph.add_conditional_edges("prepare_node", map_to_synthesis, ["synthesize_node"])
    graph.add_edge("synthesize_node", "collect_audio_node")
    graph.add_edge("collect_audio_node", END)
    return graph.compile()


def run_speech_pipeline(text: str, voice: str, options: TTSOptions) -> dict:
    """Execute the full speech pipeline and return sorted audio_results."""
    graph = build_speech_graph()
    initial_state: SpeechPipelineState = {
        "text": text,
        "voice": voice,
        "options": options,
        "chunks": [],
        "audio_results": [],
        "sorted_audio": [],
    }
    return graph.invoke(initial_state)


def synthesize_speech(text: str, voice: str) -> bytes:
    """Call the OpenAI TTS API and return audio bytes."""
    from openai import OpenAI

    client = OpenAI()
    response = client.audio.speech.create(
        model=TTS_MODEL,
        voice=voice,  # type: ignore[arg-type]
        instructions=VOICE_INSTRUCTIONS,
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


def speak_text(text: str, voice: str, context, options: Optional[TTSOptions] = None) -> None:
    """High-level function: synthesize and play text, handling chunking automatically.

    Args:
        text: The text to synthesize.
        voice: TTS voice identifier.
        context: CLIContext instance used for info messages.
        options: Processing options (summarize, language, is_markdown).
    """
    options = options or {}
    context.info("Preparing speech...", fg="cyan")
    result = run_speech_pipeline(text, voice, options)
    chunks = result["sorted_audio"]

    for i, (_, audio_bytes) in enumerate(chunks, start=1):
        if len(chunks) > 1:
            context.info(f"Playing part {i}/{len(chunks)}...", fg="cyan")
        play_audio(audio_bytes)
