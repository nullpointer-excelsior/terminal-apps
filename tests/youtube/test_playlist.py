"""Unit tests for youtube/playlist.py."""
from click.testing import CliRunner

from youtube.playlist import build_playlist_opts, playlist_cmd


class TestBuildPlaylistOpts:
    def test_sets_noplaylist_false(self, tmp_path):
        opts = build_playlist_opts("best", str(tmp_path), audio_only=False, limit=None)
        assert opts["noplaylist"] is False

    def test_applies_limit(self, tmp_path):
        opts = build_playlist_opts("best", str(tmp_path), audio_only=False, limit=5)
        assert opts["playlistend"] == 5

    def test_no_limit_no_playlistend(self, tmp_path):
        opts = build_playlist_opts("best", str(tmp_path), audio_only=False, limit=None)
        assert "playlistend" not in opts

    def test_preserves_audio_postprocessor(self, tmp_path):
        opts = build_playlist_opts("best", str(tmp_path), audio_only=True, limit=2)
        assert opts["postprocessors"][0]["preferredquality"] == "0"


class TestPlaylistProgress:
    def test_progress_shows_index(self, mocker):
        mock_progress = mocker.patch("youtube.playlist._make_progress")
        ctx = mock_progress.return_value
        ctx.__enter__.return_value = ctx
        ctx.add_task.return_value = 0
        from youtube import playlist as playlist_mod

        hook = playlist_mod._playlist_progress_hook
        ctx_enter = ctx

        with mock_progress():
            playlist_mod._active_progress = ctx_enter
            playlist_mod._active_task_id = ctx_enter.add_task("Playlist")

            d = {
                "status": "downloading",
                "downloaded_bytes": 0,
                "total_bytes": 1,
                "info_dict": {"playlist_index": 2, "playlist_count": 10},
            }
            hook(d)
            ctx_enter.update.assert_called()

        playlist_mod._active_progress = None
        playlist_mod._active_task_id = None


class TestPlaylistCmd:
    def test_cli_applies_limit(self, mock_youtube_dl, tmp_path, mocker):
        runner = CliRunner()
        mock_make_progress = mocker.patch("youtube.playlist._make_progress")
        ctx = mock_make_progress.return_value
        ctx.__enter__.return_value = ctx
        ctx.add_task.return_value = 0

        result = runner.invoke(
            playlist_cmd,
            ["https://www.youtube.com/playlist?list=PLtest", "-l", "3", "-o", str(tmp_path)],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        args, kwargs = mock_youtube_dl.call_args
        first_arg = args[0] if args else kwargs
        assert first_arg.get("playlistend") == 3
        assert first_arg.get("noplaylist") is False
