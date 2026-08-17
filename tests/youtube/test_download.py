"""Unit tests for youtube/download.py."""
from click.testing import CliRunner

from youtube.download import DEFAULT_FORMAT, build_ydl_opts, download_cmd
from youtube.download import _progress_hook


class TestBuildYdlOpts:
    def test_audio_only_uses_max_quality(self, tmp_path):
        opts = build_ydl_opts(DEFAULT_FORMAT, str(tmp_path), audio_only=True, playlist_items=None)
        post = opts["postprocessors"][0]
        assert post["key"] == "FFmpegExtractAudio"
        assert post["preferredcodec"] == "mp3"
        assert post["preferredquality"] == "0"
        assert post["preferredquality"] != "192"

    def test_default_format_selector(self, tmp_path):
        opts = build_ydl_opts(DEFAULT_FORMAT, str(tmp_path), audio_only=False, playlist_items=None)
        assert opts["format"] == DEFAULT_FORMAT
        assert opts["noplaylist"] is True
        assert "postprocessors" not in opts

    def test_progress_hooks_includes_hook(self, tmp_path):
        opts = build_ydl_opts(DEFAULT_FORMAT, str(tmp_path), audio_only=False, playlist_items=None)
        assert _progress_hook in opts["progress_hooks"]

    def test_playlist_items_override(self, tmp_path):
        opts = build_ydl_opts(DEFAULT_FORMAT, str(tmp_path), audio_only=False, playlist_items="1-3")
        assert opts["playlist_items"] == "1-3"


class TestProgressHook:
    def test_progress_hook_invokes_rich(self, mocker):
        mock_progress_cls = mocker.patch("youtube.download._make_progress")
        instance = mock_progress_cls.return_value
        instance.__enter__.return_value = instance
        progress_instance = mocker.Mock()
        instance.__enter__.return_value = progress_instance

        # Directly use module-level state by triggering the hook via patch
        from youtube import download as download_mod

        token = "abcd"
        progress_instance.add_task.return_value = token

        with mock_progress_cls() as ctx_enter:
            task_id = ctx_enter.add_task("Downloading", total=100)
            download_mod._active_progress = ctx_enter
            download_mod._active_task_id = task_id

            d = {
                "status": "downloading",
                "downloaded_bytes": 50,
                "total_bytes": 100,
                "_percent_str": "50.0%",
                "_speed_str": "1MiB/s",
                "_eta_str": "00:10",
            }
            _progress_hook(d)
            ctx_enter.update.assert_called()

            finished = {
                "status": "finished",
                "total_bytes": 100,
                "_total_bytes_str": "1MiB",
            }
            _progress_hook(finished)
            ctx_enter.stop.assert_called_once()

        download_mod._active_progress = None
        download_mod._active_task_id = None


class TestDownloadCmd:
    def test_cli_invokes_yt_dlp(self, mock_youtube_dl, tmp_path, mocker):
        runner = CliRunner()
        mock_make_progress = mocker.patch("youtube.download._make_progress")
        ctx = mock_make_progress.return_value
        ctx.__enter__.return_value = ctx
        ctx.add_task.return_value = 0

        result = runner.invoke(
            download_cmd,
            ["https://youtu.be/dQw4w9WgXcQ", "-o", str(tmp_path)],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        mock_youtube_dl.assert_called()

    def test_cli_audio_only_flag(self, mock_youtube_dl, tmp_path, mocker):
        runner = CliRunner()
        mock_make_progress = mocker.patch("youtube.download._make_progress")
        ctx = mock_make_progress.return_value
        ctx.__enter__.return_value = ctx
        ctx.add_task.return_value = 0

        result = runner.invoke(
            download_cmd,
            ["https://youtu.be/dQw4w9WgXcQ", "-a", "-o", str(tmp_path)],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        # Inspect the opts passed to YoutubeDL for preferredquality="0"
        call_kwargs = mock_youtube_dl.call_args.kwargs
        # mock_youtube_dl is called as YoutubeDL(**kwargs) but yt-dlp also accepts
        # positional dict; just verify it received postprocessors
        args, kwargs = mock_youtube_dl.call_args
        first_arg = args[0] if args else kwargs
        assert "postprocessors" in first_arg
        assert first_arg["postprocessors"][0]["preferredquality"] == "0"
