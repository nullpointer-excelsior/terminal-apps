"""Unit tests for the youtube CLI group registration."""
from youtube.__main__ import cli


class TestCliGroup:
    def test_cli_registers_all_commands(self):
        names = set(cli.commands.keys())
        assert "download" in names
        assert "playlist" in names
        assert "transcript" in names
        assert "metadata" in names

    def test_help_lists_all_commands(self, mocker):
        from click.testing import CliRunner

        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        for cmd in ("download", "playlist", "transcript", "metadata"):
            assert cmd in result.output
