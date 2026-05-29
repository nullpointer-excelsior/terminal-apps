"""Unit tests for ai/speech.py - CLI command verification."""
import os
from unittest.mock import MagicMock, patch
from click.testing import CliRunner
from ai.speech import speech

def test_speech_command_with_text(mocker):
    mock_speak = mocker.patch("ai.speech.speak_text")
    mock_context = MagicMock()
    
    runner = CliRunner()
    result = runner.invoke(speech, ["Hello world"], obj={"context": mock_context})
    
    assert result.exit_code == 0
    mock_speak.assert_called_once()
    args, kwargs = mock_speak.call_args
    assert args[0] == "Hello world"
    assert kwargs["options"]["summarize"] is False
    assert kwargs["options"]["language"] is None
    assert kwargs["options"]["is_markdown"] is False

def test_speech_command_with_file(mocker, tmp_path):
    mock_speak = mocker.patch("ai.speech.speak_text")
    mock_context = MagicMock()
    
    f = tmp_path / "test.txt"
    f.write_text("content from file")
    
    runner = CliRunner()
    result = runner.invoke(speech, [str(f)], obj={"context": mock_context})
    
    assert result.exit_code == 0
    mock_speak.assert_called_once()
    args, _ = mock_speak.call_args
    assert args[0] == "content from file"

def test_speech_command_with_markdown_file(mocker, tmp_path):
    mock_speak = mocker.patch("ai.speech.speak_text")
    mock_context = MagicMock()
    
    f = tmp_path / "test.md"
    f.write_text("# Markdown")
    
    runner = CliRunner()
    result = runner.invoke(speech, [str(f)], obj={"context": mock_context})
    
    assert result.exit_code == 0
    _, kwargs = mock_speak.call_args
    assert kwargs["options"]["is_markdown"] is True

def test_speech_command_with_options(mocker):
    mock_speak = mocker.patch("ai.speech.speak_text")
    mock_context = MagicMock()
    
    runner = CliRunner()
    result = runner.invoke(speech, ["Hello", "--summarize", "--language", "es"], obj={"context": mock_context})
    
    assert result.exit_code == 0
    _, kwargs = mock_speak.call_args
    assert kwargs["options"]["summarize"] is True
    assert kwargs["options"]["language"] == "Spanish"

def test_speech_command_empty_input(mocker):
    mock_context = MagicMock()
    runner = CliRunner()
    result = runner.invoke(speech, [""], obj={"context": mock_context})
    
    assert result.exit_code != 0
    assert "Input text cannot be empty" in result.output
