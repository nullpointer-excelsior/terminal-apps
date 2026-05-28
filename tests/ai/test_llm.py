"""Unit tests for ai/libs/llm.py - LLM factory, alias resolution, and invocation."""
import pytest
from unittest.mock import MagicMock

from ai.libs.llm import (
    resolve_model,
    get_llm,
    invoke_llm,
    invoke_llm_stream,
    AIInfrastructureError,
    MODEL_ALIASES,
    DEFAULT_MODEL,
)


class TestResolveModel:
    def test_resolve_model_known_alias(self):
        assert resolve_model("gpt4.1n") == "openai:gpt-4.1-nano"

    def test_resolve_model_passthrough(self):
        unknown = "openai:some-custom-model"
        assert resolve_model(unknown) == unknown

    def test_resolve_model_empty_string(self):
        assert resolve_model("") == ""

    def test_resolve_model_all_aliases_expand(self):
        for alias, expected in MODEL_ALIASES.items():
            assert resolve_model(alias) == expected


class TestGetLlm:
    def test_get_llm_instantiation(self, mock_llm_factory):
        mock_init, mock_llm = mock_llm_factory
        result = get_llm("gpt4.1n")
        mock_init.assert_called_once_with(
            model="openai:gpt-4.1-nano",
            temperature=0.7,
        )
        assert result is mock_llm

    def test_get_llm_streaming_flag(self, mock_llm_factory):
        _, mock_llm = mock_llm_factory
        get_llm("gpt4.1n", streaming=True)
        assert mock_llm.streaming is True

    def test_get_llm_streaming_false_does_not_set_flag(self, mock_llm_factory):
        _, mock_llm = mock_llm_factory
        mock_llm.streaming = False
        get_llm("gpt4.1n", streaming=False)
        # streaming attribute should not have been changed to True
        assert mock_llm.streaming is False

    def test_get_llm_wraps_error_as_ai_infrastructure_error(self, mocker):
        mocker.patch(
            "ai.libs.llm.init_chat_model",
            side_effect=RuntimeError("bad model"),
        )
        with pytest.raises(AIInfrastructureError, match="Failed to initialize model"):
            get_llm("openai:nonexistent-model")


class TestInvokeLlm:
    def test_invoke_llm_builds_messages_correctly(self, mock_llm_factory):
        from langchain_core.messages import HumanMessage, SystemMessage

        _, mock_llm = mock_llm_factory
        mock_response = MagicMock()
        mock_response.content = "hello"
        mock_llm.invoke.return_value = mock_response

        invoke_llm("my prompt", system_message="be helpful")

        call_args = mock_llm.invoke.call_args[0][0]
        assert isinstance(call_args[0], SystemMessage)
        assert call_args[0].content == "be helpful"
        assert isinstance(call_args[1], HumanMessage)
        assert call_args[1].content == "my prompt"

    def test_invoke_llm_returns_content(self, mock_llm_factory):
        _, mock_llm = mock_llm_factory
        mock_response = MagicMock()
        mock_response.content = "response text"
        mock_llm.invoke.return_value = mock_response

        result = invoke_llm("prompt")
        assert result == "response text"

    def test_invoke_llm_reraises_errors(self, mock_llm_factory):
        _, mock_llm = mock_llm_factory
        mock_llm.invoke.side_effect = ValueError("network error")

        with pytest.raises(AIInfrastructureError, match="LLM invocation failed"):
            invoke_llm("prompt")


class TestInvokeLlmStream:
    def test_invoke_llm_stream_yields_chunks_with_content(self, mock_llm_factory):
        _, mock_llm = mock_llm_factory
        chunk1 = MagicMock()
        chunk1.content = "hello "
        chunk2 = MagicMock()
        chunk2.content = "world"
        mock_llm.stream.return_value = iter([chunk1, chunk2])

        result = list(invoke_llm_stream("prompt"))
        assert result == ["hello ", "world"]

    def test_invoke_llm_stream_skips_chunks_without_content(self, mock_llm_factory):
        _, mock_llm = mock_llm_factory
        chunk_with = MagicMock(spec=["content"])
        chunk_with.content = "data"
        chunk_without = "plain string"
        mock_llm.stream.return_value = iter([chunk_with, chunk_without])

        result = list(invoke_llm_stream("prompt"))
        assert "data" in result

    def test_invoke_llm_stream_reraises_errors(self, mock_llm_factory):
        _, mock_llm = mock_llm_factory
        mock_llm.stream.side_effect = RuntimeError("stream broke")

        with pytest.raises(AIInfrastructureError, match="Streaming failed"):
            list(invoke_llm_stream("prompt"))
