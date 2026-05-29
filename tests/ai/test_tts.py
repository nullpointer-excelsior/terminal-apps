"""Unit tests for ai/libs/tts.py — TTS pipeline, chunking, and audio playback."""
import os
import pytest
from unittest.mock import MagicMock, patch, call

from ai.libs.tts import (
    TTS_CHAR_LIMIT,
    TEXT_CHUNK_SEPARATOR,
    calculate_chunks_needed,
    split_node,
    collect_audio_node,
    map_to_synthesis,
    play_audio,
    speak_text,
    synthesize_speech,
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
# split_node
# ---------------------------------------------------------------------------

class TestSplitNode:
    def test_split_node_parses_separator(self, mocker):
        raw = f"chunk one{TEXT_CHUNK_SEPARATOR}chunk two{TEXT_CHUNK_SEPARATOR}chunk three"
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=raw)
        mocker.patch("ai.libs.tts.ChatOpenAI", return_value=mock_llm)

        state = {"text": "some text", "num_chunks": 3, "chunks": []}
        result = split_node(state)

        assert result["chunks"] == ["chunk one", "chunk two", "chunk three"]

    def test_split_node_filters_empty_chunks(self, mocker):
        raw = f"chunk one{TEXT_CHUNK_SEPARATOR}   {TEXT_CHUNK_SEPARATOR}chunk two"
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=raw)
        mocker.patch("ai.libs.tts.ChatOpenAI", return_value=mock_llm)

        state = {"text": "some text", "num_chunks": 2, "chunks": []}
        result = split_node(state)

        assert result["chunks"] == ["chunk one", "chunk two"]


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

    def test_collect_audio_node_single_result(self):
        state = {"audio_results": [(0, b"only")]}
        result = collect_audio_node(state)
        assert result["sorted_audio"] == [(0, b"only")]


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
        assert sends[0].arg["voice"] == "marin"
        assert sends[1].arg["index"] == 1
        assert sends[1].arg["chunk"] == "world"

    def test_map_to_synthesis_empty_chunks(self):
        state = {"chunks": [], "voice": "alloy"}
        sends = map_to_synthesis(state)
        assert sends == []


# ---------------------------------------------------------------------------
# play_audio
# ---------------------------------------------------------------------------

class TestPlayAudio:
    def test_play_audio_uses_afplay_on_macos(self, mocker, tmp_path):
        mocker.patch("os.path.exists", side_effect=lambda p: p == "/usr/bin/afplay")
        mock_run = mocker.patch("subprocess.run")
        mocker.patch("os.unlink")

        play_audio(b"fake_audio")

        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert args[0] == "afplay"

    def test_play_audio_uses_aplay_on_linux(self, mocker):
        mocker.patch("os.path.exists", side_effect=lambda p: p == "/usr/bin/aplay")
        mock_run = mocker.patch("subprocess.run")
        mocker.patch("os.unlink")

        play_audio(b"fake_audio")

        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert args[0] == "aplay"

    def test_play_audio_raises_runtime_error_without_player(self, mocker):
        mocker.patch("os.path.exists", return_value=False)
        mocker.patch("os.unlink")

        with pytest.raises(RuntimeError, match="No supported audio player found"):
            play_audio(b"fake_audio")

    def test_play_audio_cleanup_temp_file_in_finally(self, mocker):
        mocker.patch("os.path.exists", return_value=False)
        mock_unlink = mocker.patch("os.unlink")

        with pytest.raises(RuntimeError):
            play_audio(b"fake_audio")

        mock_unlink.assert_called_once()


# ---------------------------------------------------------------------------
# speak_text
# ---------------------------------------------------------------------------

class TestSpeakText:
    def test_speak_text_short_text_calls_synthesize_directly(self, mocker, cli_context):
        mock_synthesize = mocker.patch("ai.libs.tts.synthesize_speech", return_value=b"audio")
        mock_play = mocker.patch("ai.libs.tts.play_audio")

        speak_text("Hello world", voice="marin", context=cli_context)

        mock_synthesize.assert_called_once_with("Hello world", voice="marin")
        mock_play.assert_called_once_with(b"audio")

    def test_speak_text_long_text_uses_pipeline(self, mocker, cli_context):
        long_text = "a" * (TTS_CHAR_LIMIT + 1)
        mock_pipeline = mocker.patch(
            "ai.libs.tts.run_speech_pipeline",
            return_value={"sorted_audio": [(0, b"part1"), (1, b"part2")]},
        )
        mock_play = mocker.patch("ai.libs.tts.play_audio")

        speak_text(long_text, voice="alloy", context=cli_context)

        mock_pipeline.assert_called_once()
        assert mock_play.call_count == 2

    def test_speak_text_exact_limit_calls_synthesize_directly(self, mocker, cli_context):
        text = "a" * TTS_CHAR_LIMIT
        mock_synthesize = mocker.patch("ai.libs.tts.synthesize_speech", return_value=b"audio")
        mock_play = mocker.patch("ai.libs.tts.play_audio")

        speak_text(text, voice="nova", context=cli_context)

        mock_synthesize.assert_called_once()
        mock_play.assert_called_once()
