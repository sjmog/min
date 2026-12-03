"""min keeps itself up to date: a newer commit of the repository it was installed from is installed in the
background, and the terminal goes on in it once it is idle (ui.Interactive.update_when_idle)."""
from __future__ import annotations

import importlib.metadata
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

DIST = "min"                        # the distribution name, as uv and pipx know it
SOURCE = "git+https://github.com/sjmog/min"     # where install.sh builds it from; not on PyPI yet
CHECK_EVERY_S = 3600


def command(prefix: Path, package_file: Path) -> list[str] | None:
    """How to upgrade this installation, judged by what installed it; None for a source checkout."""
    if "site-packages" not in package_file.resolve().parts:
        return None
    if (prefix / "uv-receipt.toml").exists():
        return ["uv", "tool", "upgrade", DIST]
    if (prefix / "pipx_metadata.json").exists():
        return ["pipx", "upgrade", DIST]
    # pip keeps an installation from a Git URL whose version has not changed, which is most new commits
    return [sys.executable, "-m", "pip", "install", "--upgrade", "--force-reinstall", SOURCE]


def installed_from() -> tuple[str, str] | None:
    """(repository, commit) this copy was built from; None unless it was installed from Git without naming a branch,
    tag or commit, which keeps it where it was put."""
    try:
        record = json.loads(importlib.metadata.distribution(DIST).read_text("direct_url.json") or "{}")
    except (importlib.metadata.PackageNotFoundError, ValueError):
        return None
    vcs = record.get("vcs_info") or {}
    return (record["url"], vcs["commit_id"]) if vcs.get("commit_id") and not vcs.get("requested_revision") else None


def newer_than(running: str) -> str | None:
    """A newer commit of min than the *running* one, installed by now: by another min window, or here, from the newest
    commit of the repository this copy came from. None when there is none: already the newest, not a Git install,
    offline, or the install failed."""
    import freehand
    source, upgrade = installed_from(), command(Path(sys.prefix), Path(freehand.__file__))
    if source is None or upgrade is None:
        return None
    repository, installed = source
    if installed == running:
        # away from the folder min works in, whose own git config (url.*.insteadOf, hooks) is not to be run
        away = {"cwd": tempfile.gettempdir(), "stdin": subprocess.DEVNULL, "capture_output": True,
                "env": {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_TERMINAL_PROMPT": "0"}}
        try:
            heads = subprocess.run(["git", "ls-remote", repository, "HEAD"], text=True, timeout=60, **away)
            if heads.returncode == 0 and heads.stdout.split()[:1] not in ([], [running]):
                subprocess.run(upgrade, timeout=600, **away)
        except (OSError, subprocess.TimeoutExpired):
            return None
        installed = (installed_from() or source)[1]
    return installed if installed != running else None
