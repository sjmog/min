"""min keeps itself up to date: a newer commit of the repository it was installed from is installed in the
background, and the terminal goes on in it the next time it is idle (ui.Interactive.update_when_idle)."""
from __future__ import annotations

import importlib.metadata
import json
import os
import subprocess
import sys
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


def installed_from() -> tuple[str, str, str] | None:
    """(repository, branch or "HEAD", commit) this copy was built from; None unless it was installed from Git."""
    try:
        record = json.loads(importlib.metadata.distribution(DIST).read_text("direct_url.json") or "{}")
    except (importlib.metadata.PackageNotFoundError, ValueError):
        return None
    vcs = record.get("vcs_info") or {}
    return (record["url"], vcs.get("requested_revision") or "HEAD", vcs["commit_id"]) if vcs.get("commit_id") else None


def install_newer() -> str | None:
    """Installs the newest commit of the repository this copy came from, when it is another one. Returns that
    commit, or None: already the newest, not a Git install, offline, or the install failed."""
    import freehand
    source, upgrade = installed_from(), command(Path(sys.prefix), Path(freehand.__file__))
    if source is None or upgrade is None:
        return None
    repository, branch, commit = source
    try:
        heads = subprocess.run(["git", "ls-remote", repository, branch], capture_output=True, text=True, timeout=60,
                               stdin=subprocess.DEVNULL, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        newest = heads.stdout.split()[0] if heads.returncode == 0 and heads.stdout.strip() else None
        if newest in (None, commit):
            return None
        return newest if subprocess.run(upgrade, capture_output=True, timeout=600).returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None
