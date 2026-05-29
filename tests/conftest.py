"""Shared pytest fixtures for terminal-apps test suite."""
import pytest
from unittest.mock import MagicMock
from ai.libs.context import CLIContext, DisplayStrategy


class FakeDisplayStrategy(DisplayStrategy):
    """Display strategy that captures output for test inspection."""

    def __init__(self):
        self.texts = []
        self.data_items = []
        self.stream_result = ""

    def display_text(self, text: str):
        self.texts.append(text)

    def display_data(self, data):
        self.data_items.append(data)

    def display_stream(self, stream_generator) -> str:
        result = "".join(stream_generator)
        self.stream_result = result
        return result


@pytest.fixture
def fake_strategy():
    """Returns a FakeDisplayStrategy that captures all output."""
    return FakeDisplayStrategy()


@pytest.fixture
def cli_context(fake_strategy):
    """Returns a CLIContext wired with a FakeDisplayStrategy."""
    return CLIContext(model="openai:gpt-4.1-mini", strategy=fake_strategy, verbose=False)


@pytest.fixture
def mock_openai_tts(mocker):
    """Mocks synthesize_speech in ai.libs.tts to return fake audio bytes."""
    return mocker.patch(
        "ai.libs.tts.synthesize_speech",
        return_value=b"fake_audio_bytes",
    )


@pytest.fixture
def mock_play_audio(mocker):
    """Mocks play_audio in ai.libs.tts to avoid real audio playback."""
    return mocker.patch("ai.libs.tts.play_audio")


@pytest.fixture
def mock_invoke_llm(mocker):
    """Mocks invoke_llm in ai.libs.llm to return a fake string response."""
    return mocker.patch(
        "ai.libs.llm.invoke_llm",
        return_value="mocked LLM response",
    )


@pytest.fixture
def mock_llm_factory(mocker):
    """Mocks init_chat_model in ai.libs.llm to return a fake LLM instance.

    Returns a tuple (mock_init, mock_llm) so tests can assert on both the
    factory call and the returned model instance.
    """
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="mocked response")
    mock_llm.stream.return_value = iter([MagicMock(content="chunk")])
    mock_init = mocker.patch("ai.libs.llm.init_chat_model", return_value=mock_llm)
    return mock_init, mock_llm


@pytest.fixture
def mock_subprocess_run(mocker):
    """Mocks subprocess.run to avoid real system command execution."""
    return mocker.patch("subprocess.run", return_value=MagicMock(returncode=0))
