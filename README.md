# AI Terminal Tools

This repository contains a collection of command-line tools powered by AI, designed to enhance productivity and streamline various tasks.

## Available Terminal Applications

-   **`ai`**: A suite of AI-powered tools for text manipulation, code development, and chat interactions.
    -   `question`: Ask general questions to ChatGPT.
    -   `grammar`: Correct grammatical errors in text.
    -   `translate`: Translate text between English and Spanish.
    -   `dev`: An expert software developer assistant.
    -   `english`: An English language tutor.
    -   `summarize`: Summarize text with customizable parameters.
    -   `screenshot`: Capture screenshots and process them with AI.
    -   `commit-generator`: Generate semantic commit messages.
    -   `transcribe`: Transcribe audio files to text.
    -   `scan-deps`: Scan a file for internal dependencies using LangGraph.
    -   `speech`: Convert text or markdown files to speech and play them.
-   **`audio`**: Tools for recording and manipulating audio.
    -   `record`: Record audio in MP3 format with pause and resume options.
-   **`youtube`**: Tools for downloading videos, audio, and transcripts from YouTube.
    -   `metadata`: Show video metadata (channel, title, description) and download the best thumbnail.
    -   `download`: Download a video or audio from YouTube.
    -   `playlist`: Download a full YouTube playlist.
    -   `transcript`: Fetch a video's transcript (auto-generated subtitles as fallback).
-   **`filekit`**: Tools for files and source code exploration.
    -   `mdcat`: Show markdown files with pretty output.
    -   `mdcode-file`: Show markdown files.
    -   `mdcode-sources`: Summarize multiple source code files into a single markdown.
    -   `mdcode-directory`: Summarize all source code within a directory.
    -   `mdcode-select`: Interactive selection of files to summarize using fzf.

## Installation

```shell
# Clone the repository
git clone <repository-url>
cd terminal-apps

# Install scripts to ~/.scripts
./install.sh

# -- env requirements
export OPENAI_API_KEY="XXX"
export AI_PROMPT_RESOURCES="$HOME/Repositories/ai-prompt-resources"

# -- Usage with uv
uv run python -m ai --help
uv run python -m filekit --help
uv run python -m audio --help
uv run python -m youtube --help
```

## Development and Testing

This project uses `pytest` for unit testing and `uv` for dependency management.

### Running Tests

Tests are isolated and use mocks for all external APIs and system commands.

```shell
# Run all tests
uv run pytest

# Run with coverage report
uv run pytest --cov=ai --cov=filekit --cov=youtube --cov-report=term-missing

# Run a specific test file
uv run pytest tests/ai/test_llm.py
```

### Test Suite Structure

-   `tests/ai/`: Unit tests for LLM factory, speech pipeline, and CLI helpers.
-   `tests/filekit/`: Unit tests for markdown utilities and system command wrappers.
-   `tests/youtube/`: Unit tests for yt-dlp option wiring, metadata, download, playlist, and transcript commands.
-   `tests/conftest.py`: Shared fixtures and global mocks for LLMs and subprocesses.

## Parameter Explanations

### General Parameters (Applicable to `ai` commands)

-   **`--model`, `-m`**: Specifies the AI model to use (e.g., `gpt4om`, `gemini`, `o1`).
-   **`--plain`**: Plain text output.
-   **`--json`**: JSON output.
-   **`--verbose`**: Verbose output (diagnostics on stderr).
-   **`userinput`**: Text input for the AI to process (can also be piped from stdin).

### `ai screenshot` Parameters

-   **`--translate`, `-tr`**: Enables image translation.
-   **`--explain`, `-e`**: Enables image explanation.
-   **`--prompt`, `-p`**: Provides a custom text prompt for image processing.
-   **`--copy`, `-c`**: Copies the response to the clipboard.

### `ai summarize` Parameters

-   **`--words`, `-w`**: Limits the summary to a specified number of words.
-   **`--sentences`, `-s`**: Limits the summary to a specified number of sentences.
-   **`--tone`, `-t`**: Sets the tone of the summary.
-   **`--audience`, `-a`**: Specifies the target audience for the summary.
-   **`--style`, `-st`**: Sets the style of the summary.
-   **`--markdown`, `-md`**: Formats the output as Markdown.
-   **`--translate`, `-tr`**: Translates the summary if necessary.

### `ai transcribe` Parameters

-   **`--copy`, `-c`**: Copies the response to the clipboard.
-   **`--language`, `-l`**: Selects the language of the audio (e.g., "en", "es").

### `ai scan-deps` Parameters

-   **`filename`**: The file path to scan for internal dependencies.
-   **`--json`**: Outputs the dependency list in JSON format.
-   **`--plain/--no-plain`**: Toggles between a plain list of files and a more verbose output.

### `ai speech` Parameters

-   **`--voice`, `-v`**: Selects the TTS voice (e.g., `alloy`, `ash`, `ballad`, `cedar`, `coral`, `echo`, `fable`, `marin`, `nova`, `onyx`, `sage`, `shimmer`, `verse`).
-   **`--summarize`, `-s`**: Summarizes the text before converting it to speech.
-   **`--language`, `-l`**: Specifies the output language using an ISO 639-1 code (e.g., `es`, `en`, `fr`).

### `ai dev` Parameters

-   **`--markdown`, `-md`**: Formats the output as Markdown.
-   **`--file`, `-f`**: Attaches a file as context for the developer assistant.

### `audio record` Parameters

-   **`record-name`**: The base name for the recorded audio file.

### `filekit mdcode-*` Parameters

-   **`src_files`**: List of source code files to summarize (for `mdcode-sources`).
-   **`directory`**: Directory containing source code files to summarize (for `mdcode-directory`).

### `youtube` Common Options (all subcommands)

-   **`--cookies-from-browser BROWSER`**: Load authentication cookies from a browser (e.g. `chrome`, `firefox`, `edge`, `safari`, `brave`). Bypasses YouTube's "Sign in to confirm you're not a bot" (HTTP 429).
-   **`--cookies FILE`**: Use a Netscape-format cookies file instead of reading from a browser directly.
-   **`--remote-components COMPONENT`**: Allow yt-dlp to fetch and run a remote challenge solver to bypass YouTube's n-challenge (nsig). Repeatable flag. Supported values: `ejs:npm` (NPM package), `ejs:github` (GitHub). Default: none (no remote code downloaded).

### `youtube metadata` Parameters

-   **`URL`**: YouTube video URL.
-   **`-o, --output`**: Directory to save the thumbnail (default: `downloads`).

### `youtube download` Parameters

-   **`URL`**: YouTube video URL.
-   **`-f, --format`**: yt-dlp format selector (default: `bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best`).
-   **`-o, --output`**: Output directory (default: `downloads`).
-   **`-a, --audio-only`**: Download audio only as MP3 at maximum quality.

### `youtube playlist` Parameters

-   **`URL`**: YouTube playlist URL.
-   **`-f, --format`**: yt-dlp format selector (default: same as `download`).
-   **`-o, --output`**: Output directory (default: `downloads`).
-   **`-a, --audio-only`**: Download audio only as MP3 at maximum quality.
-   **`-l, --limit`**: Limit to the first N videos of the playlist.

### `youtube transcript` Parameters

-   **`URL`**: YouTube video URL.
-   **`-l, --lang`**: Language code or comma-separated list (e.g. `en,es`) (default: `en`).
-   **`-o, --output`**: File path to save the transcript; if omitted prints to stdout.

### Examples

```shell
# Show video metadata + download thumbnail
./scripts/youtube.sh metadata "https://www.youtube.com/watch?v=VIDEO_ID"

# With browser cookies (bypass bot detection)
./scripts/youtube.sh metadata --cookies-from-browser brave "https://www.youtube.com/watch?v=VIDEO_ID"

# Full invocation (cookies + n-challenge solver) for current YouTube
./scripts/youtube.sh metadata --cookies-from-browser brave --remote-components ejs:npm "https://www.youtube.com/watch?v=VIDEO_ID"

# Download a video (MP4, max quality)
./scripts/youtube.sh download "https://www.youtube.com/watch?v=VIDEO_ID"

# Download audio only (MP3)
./scripts/youtube.sh download -a "https://www.youtube.com/watch?v=VIDEO_ID"

# Download a playlist (limit to first 5 videos)
./scripts/youtube.sh playlist -l 5 "https://www.youtube.com/playlist?list=PLAYLIST_ID"

# Fetch English transcript
./scripts/youtube.sh transcript "https://www.youtube.com/watch?v=VIDEO_ID"

# Fetch transcript and save to file
./scripts/youtube.sh transcript -l es -o transcript.txt "https://www.youtube.com/watch?v=VIDEO_ID"
```