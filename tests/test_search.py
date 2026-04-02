"""Tests for list --search."""

import json

import pytest

from formatting import empty_list_message
from tests.helpers import run_cmd, reset_data


def _count_entries(stdout: str) -> int:
    return sum(1 for line in stdout.splitlines() if line.strip().startswith("[") and "]" in line)


@pytest.fixture
def clean() -> None:
    from storage import set_storage_override
    set_storage_override(None)
    reset_data()
    yield


class TestListSearch:
    def test_search_case_insensitive(self, clean) -> None:
        run_cmd(["add", "--name", "AlphaPrompt", "--body", "no match here"])
        run_cmd(["add", "--name", "other", "--body", "contains BETA text"])
        code, out, err = run_cmd(["list", "--search", "alpha"])
        assert code == 0
        assert "AlphaPrompt" in out
        assert "other" not in out
        code, out, err = run_cmd(["list", "--search", "beta"])
        assert code == 0
        assert "other" in out

    def test_search_and_tag(self, clean) -> None:
        run_cmd(["add", "--name", "n1", "--body", "x", "--tag", "t1"])
        run_cmd(["add", "--name", "n2", "--body", "needle", "--tag", "t2"])
        run_cmd(["add", "--name", "n3", "--body", "needle", "--tag", "t1"])
        code, out, err = run_cmd(["list", "--tag", "t1", "--search", "needle"])
        assert code == 0
        assert _count_entries(out) == 1
        assert "n3" in out

    def test_search_no_match(self, clean) -> None:
        run_cmd(["add", "--name", "only", "--body", "x"])
        code, out, err = run_cmd(["list", "--search", "zzznope"])
        assert code == 0
        assert empty_list_message() in out or _count_entries(out) == 0

    def test_search_with_options(self, clean) -> None:
        run_cmd(["add", "--name", "a1", "--body", "kw"])
        run_cmd(["add", "--name", "a2", "--body", "kw"])
        code, out, err = run_cmd(["list", "--search", "kw", "--reverse", "--limit", "1", "--format", "json"])
        assert code == 0
        assert '"id"' in out and "a2" in out
        assert "a1" not in out

    def test_help_lists_search(self, clean) -> None:
        code, out, err = run_cmd(["list", "--help"])
        assert code == 0
        assert "--search" in out
