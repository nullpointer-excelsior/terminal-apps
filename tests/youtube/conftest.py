"""Shared pytest fixtures for the youtube test suite.

All fixtures mock external network libraries to keep the suite headless.
"""
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def mock_youtube_dl(mocker):
    """Mocks yt_dlp.YoutubeDL so no network calls happen during tests.

    Returns a MagicMock that supports the context-manager protocol
    (``with YoutubeDL(opts) as ydl``), so the value yielded by ``__enter__``
    is itself a MagicMock available as ``mock_youtube_dl.return_value.__enter__.return_value``.
    """
    mock_cls = mocker.patch("yt_dlp.YoutubeDL")
    instance = MagicMock()
    instance.extract_info.return_value = {
        "id": "abc123",
        "title": "Mock Title",
        "channel": "Mock Channel",
        "description": "Mock description",
        "thumbnail": "https://example.com/thumb.jpg",
        "thumbnails": [
            {"url": "https://example.com/thumb_small.jpg", "width": 100, "height": 100},
            {"url": "https://example.com/thumb_large.jpg", "width": 1280, "height": 720},
        ],
    }
    instance.prepare_filename.return_value = "/tmp/Mock Title.mp4"
    mock_cls.return_value.__enter__.return_value = instance
    return mock_cls


@pytest.fixture
def mock_transcript_api(mocker):
    """Mocks youtube_transcript_api.YouTubeTranscriptApi.

    Returns a MagicMock class whose instance's ``fetch`` method yields a
    list of dicts with ``text`` keys (matching the snippets returned by the
    real library). Tests can override attributes/return values per case.
    """
    mock_cls = mocker.patch("youtube_transcript_api.YouTubeTranscriptApi")
    instance = mock_cls.return_value
    instance.fetch.return_value = [
        {"text": "Hello world", "start": 0.0, "duration": 1.0},
        {"text": "Second line", "start": 1.0, "duration": 1.5},
    ]
    return mock_cls
