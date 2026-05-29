"""Unit tests for ai/libs/tts.py — TTS pipeline, preparing text, and audio playback."""
import pytest
from unittest.mock import MagicMock

from ai.libs.tts import (
    TTS_CHAR_LIMIT,
    TextChunks,
    calculate_chunks_needed,
    collect_audio_node,
    map_to_synthesis,
    play_audio,
    prepare_node,
    speak_text,
)
from langgraph.types import Send


# ---------------------------------------------------------------------------
# calculate_chunks_needed
# ---------------------------------------------------------------------------

class TestCalculateChunksNeeded:
    def test_calculate_chunks_needed_single_chunk(self):
        text = "a" * (TTS_CHAR_LIMIT - 1)
        assert calculate_chunks_needed(text) == 1

    def test_calculate_chunks_needed_exact_limit(self):
        text = "a" * TTS_CHAR_LIMIT
        assert calculate_chunks_needed(text) == 1

    def test_calculate_chunks_needed_one_over_limit(self):
        text = "a" * (TTS_CHAR_LIMIT + 1)
        assert calculate_chunks_needed(text) == 2

    def test_calculate_chunks_needed_multiple_chunks(self):
        text = "a" * (TTS_CHAR_LIMIT * 3)
        assert calculate_chunks_needed(text) == 3


# ---------------------------------------------------------------------------
# prepare_node
# ---------------------------------------------------------------------------

class TestPrepareNode:
    def test_prepare_node_skips_llm_if_not_needed(self):
        state = {"text": "  short text  ", "options": {}}
        result = prepare_node(state)
        assert result["chunks"] == ["short text"]

    def test_prepare_node_uses_llm_for_summarize(self, mocker):
        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value = mock_llm
        mock_llm.invoke.return_value = TextChunks(chunks=["summary"])
        mocker.patch("ai.libs.tts.ChatOpenAI", return_value=mock_llm)

        state = {"text": "some text", "options": {"summarize": True}}
        result = prepare_node(state)

        assert result["chunks"] == ["summary"]
        mock_llm.invoke.assert_called_once()

    def test_prepare_node_uses_llm_for_long_text(self, mocker):
        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value = mock_llm
        mock_llm.invoke.return_value = TextChunks(chunks=["chunk1", "chunk2"])
        mocker.patch("ai.libs.tts.ChatOpenAI", return_value=mock_llm)

        long_text = "a" * (TTS_CHAR_LIMIT + 1)
        state = {"text": long_text, "options": {}}
        result = prepare_node(state)

        assert result["chunks"] == ["chunk1", "chunk2"]


# ---------------------------------------------------------------------------
# collect_audio_node
# ---------------------------------------------------------------------------

class TestCollectAudioNode:
    def test_collect_audio_node_sorts_by_index(self):
        state = {
            "audio_results": [(2, b"third"), (0, b"first"), (1, b"second")],
        }
        result = collect_audio_node(state)
        indices = [idx for idx, _ in result["sorted_audio"]]
        assert indices == [0, 1, 2]


# ---------------------------------------------------------------------------
# map_to_synthesis
# ---------------------------------------------------------------------------

class TestMapToSynthesis:
    def test_map_to_synthesis_generates_send_per_chunk(self):
        state = {
            "chunks": ["hello", "world"],
            "voice": "marin",
        }
        sends = map_to_synthesis(state)

        assert len(sends) == 2
        assert all(isinstance(s, Send) for s in sends)
        assert sends[0].arg["index"] == 0
        assert sends[0].arg["chunk"] == "hello"
        assert sends[1].arg["index"] == 1
        assert sends[1].arg["chunk"] == "world"


# ---------------------------------------------------------------------------
# play_audio
# ---------------------------------------------------------------------------

class TestPlayAudio:
    def test_play_audio_uses_afplay_on_macos(self, mocker):
        mocker.patch("os.path.exists", side_effect=lambda p: p == "/usr/bin/afplay")
        mock_run = mocker.patch("subprocess.run")
        mocker.patch("os.unlink")

        play_audio(b"fake_audio")

        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert args[0] == "afplay"

    def test_play_audio_raises_runtime_error_without_player(self, mocker):
        mocker.patch("os.path.exists", return_value=False)
        mocker.patch("os.unlink")

        with pytest.raises(RuntimeError, match="No supported audio player found"):
            play_audio(b"fake_audio")


# ---------------------------------------------------------------------------
# speak_text
# ---------------------------------------------------------------------------

class TestSpeakText:
    def test_speak_text_calls_pipeline_and_plays(self, mocker, cli_context):
        mock_pipeline = mocker.patch(
            "ai.libs.tts.run_speech_pipeline",
            return_value={"sorted_audio": [(0, b"audio")]},
        )
        mock_play = mocker.patch("ai.libs.tts.play_audio")

        speak_text("Hello world", voice="marin", context=cli_context)

        mock_pipeline.assert_called_once()
        mock_play.assert_called_once_with(b"audio")

    def test_speak_text_with_options(self, mocker, cli_context):
        mock_pipeline = mocker.patch(
            "ai.libs.tts.run_speech_pipeline",
            return_value={"sorted_audio": [(0, b"audio")]},
        )
        mocker.patch("ai.libs.tts.play_audio")

        options = {"summarize": True, "language": "Spanish"}
        speak_text("Hello", voice="alloy", context=cli_context, options=options)

        mock_pipeline.assert_called_once_with("Hello", "alloy", options)
