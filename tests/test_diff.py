"""Tests for diff version headers."""

import pytest

from formatting import format_diff_fromfile_tofile
from tests.helpers import run_cmd, reset_data


@pytest.fixture
def clean() -> None:
    from storage import set_storage_override
    set_storage_override(None)
    reset_data()
    yield


class TestDiffLabels:
    def test_backward_compat(self) -> None:
        a, b = format_diff_fromfile_tofile(1, 2)
        assert a == "id=1" and b == "id=2"

    def test_with_version(self) -> None:
        a, b = format_diff_fromfile_tofile(1, 2, {"id": 1, "version": 3}, {"id": 2, "version": 5})
        assert a == "id=1 (v3)" and b == "id=2 (v5)"

    def test_missing_version(self) -> None:
        a, b = format_diff_fromfile_tofile(1, 2, {"id": 1, "name": "x"}, {"id": 2, "version": 2})
        assert a == "id=1" and b == "id=2 (v2)"

    def test_bad_version(self) -> None:
        a, b = format_diff_fromfile_tofile(1, 2, {"id": 1, "version": "oops"}, {"id": 2, "version": None})
        assert a == "id=1" and b == "id=2"


class TestDiffCli:
    def test_diff_shows_version(self, clean) -> None:
        run_cmd(["add", "--name", "a", "--body", "AAA"])
        run_cmd(["add", "--name", "b", "--body", "BBB"])
        code, out, _ = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0
        assert "id=1 (v1)" in out and "id=2 (v1)" in out

    def test_diff_after_update(self, clean) -> None:
        run_cmd(["add", "--name", "a", "--body", "X"])
        run_cmd(["add", "--name", "b", "--body", "Y"])
        run_cmd(["update", "--id", "1", "--body", "Z"])
        code, out, _ = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0
        assert "id=1 (v2)" in out and "id=2 (v1)" in out
