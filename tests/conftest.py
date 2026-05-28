"""Shared pytest fixtures for terminal-apps test suite."""
import pytest
from unittest.mock import MagicMock


@pytest.fixture
def mock_llm_factory(mocker):
    """Mocks langchain.chat_models.init_chat_model to avoid real LLM calls.

    Returns the mock object so tests can configure return values and assert calls.
    """
    mock_llm = MagicMock()
    mock_init = mocker.patch("ai.libs.llm.init_chat_model", return_value=mock_llm)
    return mock_init, mock_llm


@pytest.fixture
def mock_openai_tts(mocker):
    """Mocks ai.speech.synthesize_speech to avoid real OpenAI TTS calls.

    Returns the mock so tests can configure return values (bytes).
    """
    return mocker.patch("ai.speech.synthesize_speech", return_value=b"audio_bytes")


@pytest.fixture
def mock_subprocess_run(mocker):
    """Mocks subprocess.run to avoid executing real system commands.

    Returns the mock object.
    """
    return mocker.patch("subprocess.run")


@pytest.fixture
def mock_subprocess_popen(mocker):
    """Mocks subprocess.Popen to avoid executing real system commands.

    Returns the mock object.
    """
    return mocker.patch("subprocess.Popen")
