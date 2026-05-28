"""Unit tests for ai/libs/cli.py - argument/stdin reading logic."""
import io
import pytest
import click
from unittest.mock import MagicMock

from ai.libs.cli import get_argument_or_stdin


class TestGetArgumentOrStdin:
    def test_get_argument_or_stdin_with_direct_value(self):
        result = get_argument_or_stdin(None, None, "hello")
        assert result == "hello"

    def test_get_argument_or_stdin_reads_from_stdin(self, monkeypatch):
        fake_stdin = io.StringIO("piped content")
        fake_stdin.isatty = lambda: False
        monkeypatch.setattr("sys.stdin", fake_stdin)

        result = get_argument_or_stdin(None, None, None)
        assert result == "piped content"

    def test_get_argument_or_stdin_raises_on_empty_tty(self, monkeypatch):
        fake_stdin = MagicMock()
        fake_stdin.isatty.return_value = True
        monkeypatch.setattr("sys.stdin", fake_stdin)

        with pytest.raises(click.BadArgumentUsage):
            get_argument_or_stdin(None, None, None)

    def test_get_argument_or_stdin_raises_on_empty_stdin_content(self, monkeypatch):
        fake_stdin = io.StringIO("   ")
        fake_stdin.isatty = lambda: False
        monkeypatch.setattr("sys.stdin", fake_stdin)

        with pytest.raises(click.BadArgumentUsage):
            get_argument_or_stdin(None, None, None)
