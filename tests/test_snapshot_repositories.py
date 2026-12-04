"""A checkpoint stores a nested repository as a gitlink, not its files, so a restore must not delete it."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from min.snapshots import SnapshotError, Snapshots


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", "-c", "commit.gpgsign=false",
                    "-c", "maintenance.auto=false", "-c", "gc.auto=0", *args], cwd=cwd, check=True,
                   capture_output=True)


def test_restore_refuses_to_delete_a_nested_repository(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    (work / "a.txt").write_text("one\n")
    (tmp_path / "session").mkdir()
    snaps = Snapshots(tmp_path / "session", work)
    commit = snaps.checkpoint("before")
    assert commit
    inner = work / "inner"
    inner.mkdir()
    git(inner, "init", "-q")
    (inner / "tracked.txt").write_text("t\n")
    git(inner, "add", "tracked.txt")
    git(inner, "commit", "-qm", "initial")
    (inner / "draft.txt").write_text("uncommitted work\n")
    (work / "a.txt").write_text("two\n")
    with pytest.raises(SnapshotError, match="nested Git repository at inner"):
        snaps.restore_to(commit)
    assert (inner / "draft.txt").read_text() == "uncommitted work\n"
    assert (work / "a.txt").read_text() == "two\n"   # nothing changed at all


def test_restore_without_a_nested_repository_still_works(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    (work / "a.txt").write_text("one\n")
    (tmp_path / "session").mkdir()
    snaps = Snapshots(tmp_path / "session", work)
    commit = snaps.checkpoint("before")
    (work / "a.txt").write_text("two\n")
    (work / "plain").mkdir()
    (work / "plain" / "b.txt").write_text("b\n")
    snaps.restore_to(commit)
    assert (work / "a.txt").read_text() == "one\n"
    assert not (work / "plain" / "b.txt").exists()
