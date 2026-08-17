"""Unit tests for youtube/metadata.py and the thumbnail helpers."""
import urllib.request

from youtube.libs.metadata import download_thumbnail, pick_best_thumbnail
from youtube.metadata import fetch_metadata, metadata_cmd


class TestPickBestThumbnail:
    def test_picks_largest_thumbnail(self):
        thumbnails = [
            {"url": "https://x/small.jpg", "width": 100, "height": 100},
            {"url": "https://x/big.jpg", "width": 1280, "height": 720},
            {"url": "https://x/mid.jpg", "width": 640, "height": 360},
        ]
        assert pick_best_thumbnail(thumbnails, None) == "https://x/big.jpg"

    def test_falls_back_when_no_dimensions(self):
        thumbnails = [{"url": "https://x/no-size.jpg"}]
        assert pick_best_thumbnail(thumbnails, "https://x/fallback.jpg") == "https://x/fallback.jpg"

    def test_empty_list_uses_fallback(self):
        assert pick_best_thumbnail([], "https://x/fallback.jpg") == "https://x/fallback.jpg"


class TestDownloadThumbnail:
    def test_downloads_via_urllib(self, mocker, tmp_path):
        mock_urlretrieve = mocker.patch.object(urllib.request, "urlretrieve")
        result = download_thumbnail("https://x/thumb.jpg", str(tmp_path), "vid123")
        mock_urlretrieve.assert_called_once()
        args, _ = mock_urlretrieve.call_args
        assert args[0] == "https://x/thumb.jpg"
        assert result.endswith("vid123.jpg")


class TestMetadataCommand:
    def test_metadata_picks_largest_thumbnail(self, mock_youtube_dl, tmp_path, mocker):
        mock_console = mocker.patch("youtube.metadata.console")
        mock_urlretrieve = mocker.patch.object(urllib.request, "urlretrieve")

        ydl_instance = mock_youtube_dl.return_value.__enter__.return_value
        ydl_instance.extract_info.return_value = {
            "id": "abcdef12345",
            "channel": "ChannelX",
            "title": "Title Y",
            "description": "Long description",
            "thumbnail": "https://x/fallback.jpg",
            "thumbnails": [
                {"url": "https://x/small.jpg", "width": 100, "height": 100},
                {"url": "https://x/big.jpg", "width": 1920, "height": 1080},
            ],
        }

        result = fetch_metadata("https://youtu.be/abcdef12345", str(tmp_path))
        assert result["_thumbnail_path"].endswith("abcdef12345.jpg")
        mock_urlretrieve.assert_called_once()
        args, _ = mock_urlretrieve.call_args
        assert args[0] == "https://x/big.jpg"

    def test_metadata_no_thumbnail_does_not_crash(self, mock_youtube_dl, tmp_path, mocker):
        mock_console = mocker.patch("youtube.metadata.console")
        ydl_instance = mock_youtube_dl.return_value.__enter__.return_value
        ydl_instance.extract_info.return_value = {
            "id": "vid",
            "channel": "C",
            "title": "T",
            "description": "D",
        }
        result = fetch_metadata("https://youtu.be/vid", str(tmp_path))
        assert result["_thumbnail_path"] is None

    def test_cli_runs(self, mock_youtube_dl, tmp_path, mocker):
        mock_console = mocker.patch("youtube.metadata.console")
        mocker.patch.object(urllib.request, "urlretrieve")

        from click.testing import CliRunner

        runner = CliRunner()
        result = runner.invoke(
            metadata_cmd,
            ["https://youtu.be/abcdef12345", "-o", str(tmp_path)],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
