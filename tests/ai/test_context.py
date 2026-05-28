"""Unit tests for ai/libs/context.py - CLIContext display and logging strategy."""
from unittest.mock import MagicMock, patch
import io

from ai.libs.context import CLIContext


def make_context(verbose: bool = False) -> tuple[CLIContext, MagicMock]:
    strategy = MagicMock()
    ctx = CLIContext(model="test-model", strategy=strategy, verbose=verbose)
    return ctx, strategy


class TestCLIContextDisplay:
    def test_cli_context_display_dispatches_to_display_text(self):
        ctx, strategy = make_context()
        ctx.display("some text")
        strategy.display_text.assert_called_once_with("some text")
        strategy.display_data.assert_not_called()

    def test_cli_context_display_dispatches_to_display_data(self):
        ctx, strategy = make_context()
        ctx.display({"key": "value"})
        strategy.display_data.assert_called_once_with({"key": "value"})
        strategy.display_text.assert_not_called()


class TestCLIContextLog:
    def test_cli_context_log_writes_when_verbose_true(self):
        ctx, _ = make_context(verbose=True)
        with patch("click.echo") as mock_echo:
            ctx.log("debug message")
            mock_echo.assert_called_once()

    def test_cli_context_log_suppresses_when_verbose_false(self):
        ctx, _ = make_context(verbose=False)
        with patch("click.echo") as mock_echo:
            ctx.log("debug message")
            mock_echo.assert_not_called()


class TestCLIContextInfo:
    def test_cli_context_info_always_writes_to_stderr(self):
        ctx, _ = make_context(verbose=False)
        with patch("click.echo") as mock_echo:
            ctx.info("status update", fg="cyan")
            mock_echo.assert_called_once()
            # Verify err=True (written to stderr)
            call_kwargs = mock_echo.call_args[1]
            assert call_kwargs.get("err") is True
