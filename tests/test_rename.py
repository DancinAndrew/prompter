"""Tests for rename command."""

import pytest

from tests.helpers import run_cmd, reset_data


@pytest.fixture
def clean() -> None:
    from storage import set_storage_override
    set_storage_override(None)
    reset_data()
    yield


class TestRename:
    def test_rename_success(self, clean) -> None:
        run_cmd(["add", "--name", "old", "--body", "body-keep"])
        code, out, err = run_cmd(["rename", "--id", "1", "--name", "new-name"])
        assert code == 0
        assert "Renamed" in out and "new-name" in out
        code, out, err = run_cmd(["get", "--id", "1"])
        assert "name: new-name" in out
        assert "body: body-keep" in out

    def test_created_at_unchanged(self, clean) -> None:
        run_cmd(["add", "--name", "a", "--body", "b"])
        code, out, _ = run_cmd(["get", "--id", "1"])
        created = [ln for ln in out.splitlines() if ln.startswith("created_at:")][0]
        run_cmd(["rename", "--id", "1", "--name", "renamed"])
        code, out, _ = run_cmd(["get", "--id", "1"])
        created2 = [ln for ln in out.splitlines() if ln.startswith("created_at:")][0]
        assert created == created2

    def test_tags_unchanged(self, clean) -> None:
        run_cmd(["add", "--name", "n", "--body", "b", "--tag", "t1"])
        run_cmd(["rename", "--id", "1", "--name", "nn"])
        code, out, _ = run_cmd(["get", "--id", "1"])
        assert "tags: t1" in out

    def test_id_not_found(self, clean) -> None:
        code, _, err = run_cmd(["rename", "--id", "999", "--name", "x"])
        assert code == 1
        assert "ID not found" in err

    def test_empty_name(self, clean) -> None:
        run_cmd(["add", "--name", "a", "--body", "b"])
        code, _, err = run_cmd(["rename", "--id", "1", "--name", ""])
        assert code == 2
