"""Tests for cookie-based authentication wiring across yt-dlp commands."""
import urllib.request

from click.testing import CliRunner

from youtube.libs.cookies import cookies_opts, cookies_options
from youtube.libs.remote_components import remote_components_opts, remote_components_options
from youtube.download import build_ydl_opts, DEFAULT_FORMAT, download_cmd
from youtube.metadata import fetch_metadata, metadata_cmd
from youtube.playlist import build_playlist_opts, playlist_cmd


class TestCookiesOpts:
    def test_browser_only(self):
        assert cookies_opts("chrome", None) == {"cookiesfrombrowser": ("chrome",)}

    def test_cookiefile_only(self):
        assert cookies_opts(None, "/tmp/cookies.txt") == {"cookiefile": "/tmp/cookies.txt"}

    def test_both_combined(self):
        opts = cookies_opts("firefox", "/tmp/cookies.txt")
        assert opts == {"cookiesfrombrowser": ("firefox",), "cookiefile": "/tmp/cookies.txt"}

    def test_none_returns_empty(self):
        assert cookies_opts(None, None) == {}


class TestCookiesOptionsDecorator:
    def test_decorator_adds_both_options(self):
        import click

        @click.command()
        @click.argument("url")
        @cookies_options
        def cmd(url, cookies_browser, cookies_file):
            click.echo(f"{cookies_browser}|{cookies_file}")

        runner = CliRunner()
        result = runner.invoke(
            cmd,
            ["https://x", "--cookies-from-browser", "chrome", "--cookies", "/c.txt"],
        )
        assert result.exit_code == 0
        assert "chrome|/c.txt" in result.output


class TestBuildYdlOptsCookies:
    def test_cookies_merged_into_opts(self, tmp_path):
        opts = build_ydl_opts(
            DEFAULT_FORMAT, str(tmp_path), audio_only=False,
            playlist_items=None, cookies_browser="chrome", cookies_file=None,
        )
        assert opts["cookiesfrombrowser"] == ("chrome",)

    def test_cookiefile_merged_into_opts(self, tmp_path):
        opts = build_ydl_opts(
            DEFAULT_FORMAT, str(tmp_path), audio_only=False,
            playlist_items=None, cookies_browser=None, cookies_file="/c.txt",
        )
        assert opts["cookiefile"] == "/c.txt"

    def test_no_cookies_no_keys(self, tmp_path):
        opts = build_ydl_opts(
            DEFAULT_FORMAT, str(tmp_path), audio_only=False, playlist_items=None,
        )
        assert "cookiesfrombrowser" not in opts
        assert "cookiefile" not in opts


class TestBuildPlaylistOptsCookies:
    def test_cookies_propagated(self, tmp_path):
        opts = build_playlist_opts(
            "best", str(tmp_path), audio_only=False, limit=None,
            cookies_browser="firefox", cookies_file="/c.txt",
        )
        assert opts["cookiesfrombrowser"] == ("firefox",)
        assert opts["cookiefile"] == "/c.txt"
        assert opts["noplaylist"] is False


class TestMetadataCookiesPropagation:
    def test_fetch_metadata_passes_cookies_to_ydl(self, mock_youtube_dl, tmp_path, mocker):
        mocker.patch("youtube.metadata.console")
        mocker.patch.object(urllib.request, "urlretrieve")

        fetch_metadata("https://youtu.be/abcdef12345", str(tmp_path), "chrome", None)

        args, _ = mock_youtube_dl.call_args
        ydl_opts = args[0] if args else mock_youtube_dl.call_args.kwargs
        assert ydl_opts["cookiesfrombrowser"] == ("chrome",)

    def test_cli_cookies_from_browser_flag(self, mock_youtube_dl, tmp_path, mocker):
        mocker.patch("youtube.metadata.console")
        mocker.patch.object(urllib.request, "urlretrieve")

        runner = CliRunner()
        result = runner.invoke(
            metadata_cmd,
            ["https://youtu.be/abcdef12345", "-o", str(tmp_path),
             "--cookies-from-browser", "chrome"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        args, _ = mock_youtube_dl.call_args
        ydl_opts = args[0] if args else mock_youtube_dl.call_args.kwargs
        assert ydl_opts["cookiesfrombrowser"] == ("chrome",)

    def test_cli_cookies_file_flag(self, mock_youtube_dl, tmp_path, mocker):
        mocker.patch("youtube.metadata.console")
        mocker.patch.object(urllib.request, "urlretrieve")

        runner = CliRunner()
        result = runner.invoke(
            metadata_cmd,
            ["https://youtu.be/abcdef12345", "-o", str(tmp_path),
             "--cookies", str(tmp_path / "cookies.txt")],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        args, _ = mock_youtube_dl.call_args
        ydl_opts = args[0] if args else mock_youtube_dl.call_args.kwargs
        assert ydl_opts.get("cookiefile", "").endswith("cookies.txt")


class TestDownloadCookiesPropagation:
    def test_cli_download_cookies_flag(self, mock_youtube_dl, tmp_path, mocker):
        mocker.patch("youtube.download._make_progress")
        ctx = mocker.patch("youtube.download._make_progress").return_value
        ctx.__enter__.return_value = ctx
        ctx.add_task.return_value = 0

        runner = CliRunner()
        result = runner.invoke(
            download_cmd,
            ["https://youtu.be/dQw4w9WgXcQ", "-o", str(tmp_path),
             "--cookies-from-browser", "firefox"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        args, _ = mock_youtube_dl.call_args
        ydl_opts = args[0] if args else mock_youtube_dl.call_args.kwargs
        assert ydl_opts["cookiesfrombrowser"] == ("firefox",)


class TestPlaylistCookiesPropagation:
    def test_cli_playlist_cookies_flag(self, mock_youtube_dl, tmp_path, mocker):
        mocker.patch("youtube.playlist._make_progress")
        ctx = mocker.patch("youtube.playlist._make_progress").return_value
        ctx.__enter__.return_value = ctx
        ctx.add_task.return_value = 0

        runner = CliRunner()
        result = runner.invoke(
            playlist_cmd,
            ["https://www.youtube.com/playlist?list=PLtest", "-o", str(tmp_path),
             "--cookies-from-browser", "chrome"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        args, _ = mock_youtube_dl.call_args
        ydl_opts = args[0] if args else mock_youtube_dl.call_args.kwargs
        assert ydl_opts["cookiesfrombrowser"] == ("chrome",)


class TestRemoteComponentsOpts:
    def test_single_spec(self):
        assert remote_components_opts(("ejs:npm",)) == {"remote_components": ["ejs:npm"]}

    def test_multiple_specs(self):
        opts = remote_components_opts(("ejs:npm", "ejs:github"))
        assert sorted(opts["remote_components"]) == ["ejs:github", "ejs:npm"]

    def test_empty_returns_nothing(self):
        assert remote_components_opts(()) == {}
        assert remote_components_opts(None) == {}


class TestRemoteComponentsOptionsDecorator:
    def test_decorator_parses_repeated_flags(self):
        import click

        @click.command()
        @click.argument("url")
        @remote_components_options
        def cmd(url, remote_components):
            click.echo("|".join(remote_components))

        runner = CliRunner()
        result = runner.invoke(
            cmd,
            ["https://x", "--remote-components", "ejs:npm", "--remote-components", "ejs:github"],
        )
        assert result.exit_code == 0
        assert "ejs:npm|ejs:github" in result.output

    def test_decorator_no_flags_is_empty(self):
        import click

        @click.command()
        @click.argument("url")
        @remote_components_options
        def cmd(url, remote_components):
            click.echo(",".join(remote_components) or "none")

        runner = CliRunner()
        result = runner.invoke(cmd, ["https://x"])
        assert result.exit_code == 0
        assert "none" in result.output


class TestRemoteComponentsPropagation:
    def test_build_ydl_opts_propagates_remote_components(self, tmp_path):
        opts = build_ydl_opts(
            DEFAULT_FORMAT, str(tmp_path), audio_only=False,
            playlist_items=None, cookies_browser=None, cookies_file=None,
            remote_components=("ejs:npm",),
        )
        assert opts["remote_components"] == ["ejs:npm"]

    def test_build_playlist_opts_propagates_remote_components(self, tmp_path):
        opts = build_playlist_opts(
            "best", str(tmp_path), audio_only=False, limit=None,
            cookies_browser=None, cookies_file=None, remote_components=("ejs:npm",),
        )
        assert opts["remote_components"] == ["ejs:npm"]
        assert opts["noplaylist"] is False

    def test_metadata_cli_propagates_remote_components(self, mock_youtube_dl, tmp_path, mocker):
        mocker.patch("youtube.metadata.console")
        mocker.patch.object(urllib.request, "urlretrieve")

        runner = CliRunner()
        result = runner.invoke(
            metadata_cmd,
            ["https://youtu.be/abcdef12345", "-o", str(tmp_path),
             "--cookies-from-browser", "chrome", "--remote-components", "ejs:npm"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        args, _ = mock_youtube_dl.call_args
        ydl_opts = args[0] if args else mock_youtube_dl.call_args.kwargs
        assert ydl_opts["cookiesfrombrowser"] == ("chrome",)
        assert ydl_opts["remote_components"] == ["ejs:npm"]

    def test_download_cli_propagates_remote_components(self, mock_youtube_dl, tmp_path, mocker):
        mock_make_progress = mocker.patch("youtube.download._make_progress")
        ctx = mock_make_progress.return_value
        ctx.__enter__.return_value = ctx
        ctx.add_task.return_value = 0

        runner = CliRunner()
        result = runner.invoke(
            download_cmd,
            ["https://youtu.be/dQw4w9WgXcQ", "-o", str(tmp_path),
             "--remote-components", "ejs:npm"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        args, _ = mock_youtube_dl.call_args
        ydl_opts = args[0] if args else mock_youtube_dl.call_args.kwargs
        assert ydl_opts["remote_components"] == ["ejs:npm"]

    def test_playlist_cli_propagates_remote_components(self, mock_youtube_dl, tmp_path, mocker):
        mock_make_progress = mocker.patch("youtube.playlist._make_progress")
        ctx = mock_make_progress.return_value
        ctx.__enter__.return_value = ctx
        ctx.add_task.return_value = 0

        runner = CliRunner()
        result = runner.invoke(
            playlist_cmd,
            ["https://www.youtube.com/playlist?list=PLtest", "-o", str(tmp_path),
             "--remote-components", "ejs:npm"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        args, _ = mock_youtube_dl.call_args
        ydl_opts = args[0] if args else mock_youtube_dl.call_args.kwargs
        assert ydl_opts["remote_components"] == ["ejs:npm"]