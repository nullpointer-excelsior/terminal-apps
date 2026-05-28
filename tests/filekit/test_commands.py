"""Unit tests for filekit/libs/commands.py - subprocess utilities and FzfCommand."""
import subprocess
import pytest
from unittest.mock import MagicMock

from filekit.libs.commands import command_exists, FzfCommand, SystemCommandException


class TestCommandExists:
    def test_command_exists_returns_true_when_found(self, mock_subprocess_run):
        mock_subprocess_run.return_value = MagicMock(returncode=0)
        assert command_exists("git") is True

    def test_command_exists_returns_false_on_called_process_error(self, mock_subprocess_run):
        mock_subprocess_run.side_effect = subprocess.CalledProcessError(1, "which")
        assert command_exists("nonexistent-cmd") is False


class TestFzfCommand:
    def test_fzf_command_init_raises_if_fzf_not_found(self, mocker):
        mocker.patch("filekit.libs.commands.command_exists", return_value=False)
        with pytest.raises(SystemCommandException, match="fzf command not installed"):
            FzfCommand([])

    def test_fzf_command_select_file_builds_correct_path(self, mocker):
        mocker.patch("filekit.libs.commands.command_exists", return_value=True)
        mock_popen = mocker.patch("subprocess.Popen")
        mock_process = MagicMock()
        mock_process.communicate.return_value = ("myfile.txt\n", "")
        mock_popen.return_value = mock_process

        fzf = FzfCommand(["--ansi"])
        result = fzf.select_file("/some/dir")

        assert result == "/some/dir/myfile.txt"

    def test_fzf_command_select_file_returns_none_without_selection(self, mocker):
        mocker.patch("filekit.libs.commands.command_exists", return_value=True)
        mock_popen = mocker.patch("subprocess.Popen")
        mock_process = MagicMock()
        mock_process.communicate.return_value = ("", "")
        mock_popen.return_value = mock_process

        fzf = FzfCommand([])
        result = fzf.select_file(".")

        assert result is None

    def test_fzf_command_input_values_joins_with_newline(self, mocker):
        mocker.patch("filekit.libs.commands.command_exists", return_value=True)
        mock_run = mocker.patch("subprocess.run")
        mock_run.return_value = MagicMock(stdout="option1")

        fzf = FzfCommand([])
        fzf.input_values(["a", "b", "c"])

        call_kwargs = mock_run.call_args[1]
        assert call_kwargs["input"] == "a\nb\nc"
