"""Unit tests for filekit/markdown.py - pure transformation functions."""
import os
import pytest

from filekit.markdown import get_file_type, source_code_list, filter_source_code_files, IGNORE_DIRECTORIES


class TestGetFileType:
    def test_get_file_type_returns_correct_extension(self):
        assert get_file_type("script.py") == "py"
        assert get_file_type("README.md") == "md"
        assert get_file_type("data.json") == "json"

    def test_get_file_type_fallback_to_txt(self):
        assert get_file_type("Makefile") == "txt"
        assert get_file_type("noextension") == "txt"


class TestSourceCodeList:
    def test_source_code_list_formats_markdown_correctly(self):
        files = ["src/main.py", "src/utils.py"]
        result = source_code_list(files)
        assert result == "- src/main.py\n- src/utils.py"


class TestFilterSourceCodeFiles:
    def test_filter_source_code_files_excludes_ignore_directories(self, tmp_path):
        for dir_name in IGNORE_DIRECTORIES:
            ignored_dir = tmp_path / dir_name
            ignored_dir.mkdir()
            ignored_file = ignored_dir / "module.py"
            ignored_file.write_text("code")

        valid_file = tmp_path / "main.py"
        valid_file.write_text("code")

        all_files = [str(tmp_path / d / "module.py") for d in IGNORE_DIRECTORIES] + [str(valid_file)]
        result = filter_source_code_files(all_files)

        assert str(valid_file) in result
        for d in IGNORE_DIRECTORIES:
            assert str(tmp_path / d / "module.py") not in result

    def test_filter_source_code_files_excludes_non_files(self, tmp_path):
        real_file = tmp_path / "real.py"
        real_file.write_text("code")
        fake_path = str(tmp_path / "nonexistent.py")

        result = filter_source_code_files([str(real_file), fake_path])

        assert str(real_file) in result
        assert fake_path not in result
