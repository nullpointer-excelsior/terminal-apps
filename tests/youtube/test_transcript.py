"""Unit tests for youtube/transcript.py and its helpers."""
import pytest

from youtube import libs
from youtube.libs.transcript import (
    extract_video_id,
    flatten_transcript,
    is_unavailable,
    parse_cue_file,
)
from youtube.transcript import transcript_cmd


class TestExtractVideoId:
    @pytest.mark.parametrize(
        "url,expected",
        [
            ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ],
    )
    def test_extracts_from_common_forms(self, url, expected):
        assert extract_video_id(url) == expected

    def test_invalid_url_raises(self):
        with pytest.raises(ValueError):
            extract_video_id("https://example.com/foo")


class TestFlattenTranscript:
    def test_writes_plain_text(self):
        entries = [
            {"text": "Hello world", "start": 0.0, "duration": 1.0},
            {"text": "Second line", "start": 1.0, "duration": 1.5},
        ]
        result = flatten_transcript(entries)
        assert result == "Hello world\nSecond line"

    def test_skips_blank_entries(self):
        entries = [{"text": ""}, {"text": "OK"}]
        assert flatten_transcript(entries) == "OK"

    def test_handles_object_entries(self):
        class Snippet:
            text = "from object"

        assert flatten_transcript([Snippet()]) == "from object"


class TestParseCueFile:
    def test_parses_vtt(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:00.000 --> 00:00:01.000\n"
            "Hello world\n\n"
            "00:00:01.000 --> 00:00:02.000\n"
            "Second line\n"
        )
        assert parse_cue_file(vtt) == "Hello world\nSecond line"

    def test_parses_srt(self):
        srt = (
            "1\n"
            "00:00:00,000 --> 00:00:01,000\n"
            "Hello world\n\n"
            "2\n"
            "00:00:01,000 --> 00:00:02,000\n"
            "Second line\n"
        )
        assert parse_cue_file(srt) == "Hello world\nSecond line"


class TestIsUnavailable:
    def test_returns_true_for_no_transcript(self):
        from youtube_transcript_api._errors import NoTranscriptFound

        exc = NoTranscriptFound("vid", ["en"], [])
        assert is_unavailable(exc) is True


class TestTranscriptCommand:
    def test_cli_writes_plain_text(self, mock_transcript_api, tmp_path, mocker):
        mock_console = mocker.patch("youtube.transcript.console")
        out_file = tmp_path / "captions.txt"
        from click.testing import CliRunner

        runner = CliRunner()
        result = runner.invoke(
            transcript_cmd,
            ["https://youtu.be/dQw4w9WgXcQ", "-l", "en", "-o", str(out_file)],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        # fetch().fetch() was called - verify the video id and languages
        fetch_mock = mock_transcript_api.return_value.fetch
        fetch_mock.assert_called_once()
        call_args = fetch_mock.call_args
        assert call_args.args[0] == "dQw4w9WgXcQ"
        assert call_args.kwargs.get("languages") == ["en"]

        # File was written
        text = out_file.read_text(encoding="utf-8")
        assert "Hello world" in text
        assert "Second line" in text
        mock_console.print.assert_called()

    def test_fallback_to_auto_subs(self, mock_transcript_api, tmp_path, mocker):
        from youtube_transcript_api._errors import NoTranscriptFound

        mock_transcript_api.return_value.fetch.side_effect = NoTranscriptFound(
            "vid", ["en"], []
        )
        mocker.patch(
            "youtube.transcript.fetch_auto_subs",
            return_value="Auto caption line",
        )
        mock_console = mocker.patch("youtube.transcript.console")

        from click.testing import CliRunner

        runner = CliRunner()
        result = runner.invoke(
            transcript_cmd,
            ["https://youtu.be/abcdef12345", "-l", "en", "-o", str(tmp_path / "out.txt")],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        assert (tmp_path / "out.txt").read_text(encoding="utf-8") == "Auto caption line"

    def test_unavailable_exits_nonzero(self, mock_transcript_api, mocker):
        from youtube_transcript_api._errors import NoTranscriptFound

        mock_transcript_api.return_value.fetch.side_effect = NoTranscriptFound(
            "vid", ["en"], []
        )
        mocker.patch("youtube.transcript.fetch_auto_subs", return_value=None)
        mock_console = mocker.patch("youtube.transcript.console")

        from click.testing import CliRunner

        runner = CliRunner()
        result = runner.invoke(
            transcript_cmd,
            ["https://youtu.be/dQw4w9WgXcQ"],
            catch_exceptions=False,
        )
        assert result.exit_code != 0
