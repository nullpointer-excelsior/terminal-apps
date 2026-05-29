"""Unit tests for ai/screenshot.py — focuses on the --speech option integration."""
import pytest
from unittest.mock import MagicMock, patch
from click.testing import CliRunner

from ai.screenshot import screenshot, generate_temp_capture, png_to_base64


# ---------------------------------------------------------------------------
# generate_temp_capture
# ---------------------------------------------------------------------------

class TestGenerateTempCapture:
    def test_generate_temp_capture_returns_png_path(self):
        path = generate_temp_capture()
        assert path.endswith("_capture.png")

    def test_generate_temp_capture_uses_temp_dir(self, tmp_path, mocker):
        mocker.patch("tempfile.gettempdir", return_value=str(tmp_path))
        path = generate_temp_capture()
        assert path.startswith(str(tmp_path))


# ---------------------------------------------------------------------------
# png_to_base64
# ---------------------------------------------------------------------------

class TestPngToBase64:
    def test_png_to_base64_returns_base64_string(self, tmp_path):
        fake_image = tmp_path / "test.png"
        fake_image.write_bytes(b"fake_png_bytes")
        result = png_to_base64(str(fake_image))
        import base64
        assert result == base64.b64encode(b"fake_png_bytes").decode("utf-8")


# ---------------------------------------------------------------------------
# screenshot command — --speech integration
# ---------------------------------------------------------------------------

class TestScreenshotSpeechOption:
    def _make_context_obj(self, mocker, stream_response="transcribed text"):
        """Build a fake ctx.obj with a CLIContext that returns a fixed stream response."""
        fake_strategy = MagicMock()
        fake_strategy.display_stream.return_value = stream_response

        fake_context = MagicMock()
        fake_context.model = "openai:gpt-4.1-mini"
        fake_context.strategy = fake_strategy

        return {"context": fake_context}

    def test_speech_flag_calls_speak_text_with_response(self, mocker, tmp_path):
        capture_file = tmp_path / "capture.png"
        capture_file.write_bytes(b"fake_png")

        mocker.patch("ai.screenshot.generate_temp_capture", return_value=str(capture_file))
        mocker.patch("ai.screenshot.capture_screen")
        mocker.patch("ai.screenshot.png_to_base64", return_value="base64data")
        mocker.patch("ai.screenshot.invoke_llm_stream", return_value=iter(["hello"]))
        mock_speak = mocker.patch("ai.screenshot.speak_text")

        ctx_obj = self._make_context_obj(mocker, stream_response="the response text")

        runner = CliRunner()
        result = runner.invoke(
            screenshot,
            ["--speech"],
            obj=ctx_obj,
            catch_exceptions=False,
        )

        assert result.exit_code == 0
        mock_speak.assert_called_once_with("the response text", voice="marin", context=ctx_obj["context"])

    def test_speech_flag_with_custom_voice(self, mocker, tmp_path):
        capture_file = tmp_path / "capture.png"
        capture_file.write_bytes(b"fake_png")

        mocker.patch("ai.screenshot.generate_temp_capture", return_value=str(capture_file))
        mocker.patch("ai.screenshot.capture_screen")
        mocker.patch("ai.screenshot.png_to_base64", return_value="base64data")
        mocker.patch("ai.screenshot.invoke_llm_stream", return_value=iter(["hello"]))
        mock_speak = mocker.patch("ai.screenshot.speak_text")

        ctx_obj = self._make_context_obj(mocker, stream_response="spoken text")

        runner = CliRunner()
        result = runner.invoke(
            screenshot,
            ["--speech", "--voice", "nova"],
            obj=ctx_obj,
            catch_exceptions=False,
        )

        assert result.exit_code == 0
        mock_speak.assert_called_once_with("spoken text", voice="nova", context=ctx_obj["context"])

    def test_no_speech_flag_does_not_call_speak_text(self, mocker, tmp_path):
        capture_file = tmp_path / "capture.png"
        capture_file.write_bytes(b"fake_png")

        mocker.patch("ai.screenshot.generate_temp_capture", return_value=str(capture_file))
        mocker.patch("ai.screenshot.capture_screen")
        mocker.patch("ai.screenshot.png_to_base64", return_value="base64data")
        mocker.patch("ai.screenshot.invoke_llm_stream", return_value=iter(["hello"]))
        mock_speak = mocker.patch("ai.screenshot.speak_text")

        ctx_obj = self._make_context_obj(mocker, stream_response="the response")

        runner = CliRunner()
        result = runner.invoke(
            screenshot,
            [],
            obj=ctx_obj,
            catch_exceptions=False,
        )

        assert result.exit_code == 0
        mock_speak.assert_not_called()

    def test_speech_skipped_when_response_is_empty(self, mocker, tmp_path):
        capture_file = tmp_path / "capture.png"
        capture_file.write_bytes(b"fake_png")

        mocker.patch("ai.screenshot.generate_temp_capture", return_value=str(capture_file))
        mocker.patch("ai.screenshot.capture_screen")
        mocker.patch("ai.screenshot.png_to_base64", return_value="base64data")
        mocker.patch("ai.screenshot.invoke_llm_stream", return_value=iter([]))
        mock_speak = mocker.patch("ai.screenshot.speak_text")

        ctx_obj = self._make_context_obj(mocker, stream_response="")

        runner = CliRunner()
        result = runner.invoke(
            screenshot,
            ["--speech"],
            obj=ctx_obj,
            catch_exceptions=False,
        )

        assert result.exit_code == 0
        mock_speak.assert_not_called()

    def test_capture_aborted_when_file_missing(self, mocker, tmp_path):
        missing_file = str(tmp_path / "nonexistent.png")

        mocker.patch("ai.screenshot.generate_temp_capture", return_value=missing_file)
        mocker.patch("ai.screenshot.capture_screen")
        mock_speak = mocker.patch("ai.screenshot.speak_text")

        fake_context = MagicMock()
        fake_context.model = "openai:gpt-4.1-mini"

        runner = CliRunner()
        result = runner.invoke(
            screenshot,
            ["--speech"],
            obj={"context": fake_context},
            catch_exceptions=False,
        )

        assert result.exit_code == 0
        mock_speak.assert_not_called()
        fake_context.info.assert_called_with("Capture aborted", fg="yellow")
