"""Unit tests for ai/speech.py and ai/libs/tts.py - TTS pipeline, chunking, and audio playback."""
import pytest
from unittest.mock import MagicMock, patch

from ai.libs.tts import (
    calculate_chunks_needed,
    split_node,
    collect_audio_node,
    map_to_synthesis,
    play_audio,
    TTS_CHAR_LIMIT,
    TEXT_CHUNK_SEPARATOR,
)
from ai.speech import (
    run_summarize,
    run_translate,
    run_clean_markdown,
)
from langgraph.types import Send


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
        text = "a" * (TTS_CHAR_LIMIT * 3 + 1)
        assert calculate_chunks_needed(text) == 4


class TestSplitNode:
    def test_split_node_parses_separator(self, mocker):
        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.content = f"part one{TEXT_CHUNK_SEPARATOR}part two{TEXT_CHUNK_SEPARATOR}part three"
        mock_llm.invoke.return_value = mock_response
        mocker.patch("ai.libs.tts.ChatOpenAI", return_value=mock_llm)

        state = {"text": "some long text", "num_chunks": 3, "chunks": []}
        result = split_node(state)

        assert result["chunks"] == ["part one", "part two", "part three"]

    def test_split_node_filters_empty_chunks(self, mocker):
        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.content = f"part one{TEXT_CHUNK_SEPARATOR}{TEXT_CHUNK_SEPARATOR}part two"
        mock_llm.invoke.return_value = mock_response
        mocker.patch("ai.libs.tts.ChatOpenAI", return_value=mock_llm)

        state = {"text": "some text", "num_chunks": 2, "chunks": []}
        result = split_node(state)

        assert "" not in result["chunks"]
        assert len(result["chunks"]) == 2


class TestCollectAudioNode:
    def test_collect_audio_node_sorts_by_index(self):
        state = {
            "audio_results": [(2, b"audio2"), (0, b"audio0"), (1, b"audio1")],
            "text": "",
            "voice": "marin",
            "num_chunks": 3,
            "chunks": [],
            "sorted_audio": [],
        }
        result = collect_audio_node(state)
        indices = [item[0] for item in result["sorted_audio"]]
        assert indices == [0, 1, 2]


class TestMapToSynthesis:
    def test_map_to_synthesis_generates_send_per_chunk(self):
        state = {
            "text": "hello world",
            "voice": "alloy",
            "num_chunks": 2,
            "chunks": ["hello", "world"],
            "audio_results": [],
            "sorted_audio": [],
        }
        sends = map_to_synthesis(state)

        assert len(sends) == 2
        assert all(isinstance(s, Send) for s in sends)
        assert sends[0].node == "synthesize_node"
        assert sends[0].arg == {"index": 0, "chunk": "hello", "voice": "alloy"}
        assert sends[1].arg == {"index": 1, "chunk": "world", "voice": "alloy"}


class TestPlayAudio:
    def test_play_audio_uses_afplay_on_macos(self, mocker):
        mocker.patch("os.path.exists", side_effect=lambda p: p == "/usr/bin/afplay")
        mock_run = mocker.patch("subprocess.run")
        mocker.patch("os.unlink")

        play_audio(b"audio")

        mock_run.assert_called_once()
        assert mock_run.call_args[0][0][0] == "afplay"

    def test_play_audio_uses_aplay_on_linux(self, mocker):
        mocker.patch(
            "os.path.exists",
            side_effect=lambda p: p == "/usr/bin/aplay",
        )
        mock_run = mocker.patch("subprocess.run")
        mocker.patch("os.unlink")

        play_audio(b"audio")

        mock_run.assert_called_once()
        assert mock_run.call_args[0][0][0] == "aplay"

    def test_play_audio_cleanup_temp_file_in_finally(self, mocker):
        mocker.patch("os.path.exists", side_effect=lambda p: p == "/usr/bin/afplay")
        mocker.patch("subprocess.run", side_effect=RuntimeError("player failed"))
        mock_unlink = mocker.patch("os.unlink")

        with pytest.raises(RuntimeError, match="player failed"):
            play_audio(b"audio")

        mock_unlink.assert_called_once()

    def test_play_audio_raises_runtime_error_without_player(self, mocker):
        mocker.patch("os.path.exists", return_value=False)
        mocker.patch("os.unlink")

        with pytest.raises(RuntimeError, match="No supported audio player found"):
            play_audio(b"audio")


class TestRunHelpers:
    def test_run_summarize_formats_prompt_correctly(self, mocker):
        mock_invoke = mocker.patch("ai.speech.invoke_llm", return_value="summary")
        mock_ctx = MagicMock()

        result = run_summarize("my text", model="gpt4.1n", context=mock_ctx)

        assert result == "summary"
        call_prompt = mock_invoke.call_args[0][0]
        assert "my text" in call_prompt

    def test_run_translate_formats_prompt_correctly(self, mocker):
        mock_invoke = mocker.patch("ai.speech.invoke_llm", return_value="translated")
        mock_ctx = MagicMock()

        result = run_translate("hello", language="Spanish", model="gpt4.1n", context=mock_ctx)

        assert result == "translated"
        call_prompt = mock_invoke.call_args[0][0]
        assert "Spanish" in call_prompt
        assert "hello" in call_prompt

    def test_run_clean_markdown_formats_prompt_correctly(self, mocker):
        mock_invoke = mocker.patch("ai.speech.invoke_llm", return_value="clean text")
        mock_ctx = MagicMock()

        result = run_clean_markdown("# heading\n**bold**", context=mock_ctx)

        assert result == "clean text"
        call_prompt = mock_invoke.call_args[0][0]
        assert "# heading" in call_prompt
