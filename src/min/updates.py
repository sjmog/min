"""min keeps itself up to date with its releases: tags vX.Y.Z of the repository it was installed from, which cannot
be moved or deleted once pushed. A newer one is installed in the background, and the terminal goes on in it once it
is idle (ui.Interactive.update_when_idle). Merging to main reaches nobody until a release is tagged."""
from __future__ import annotations

import importlib.metadata
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

DIST = "min"                        # the distribution name, as uv and pipx know it
SOURCE_CHANGED = "source"                       # what a checkout goes on in once its source is saved
SOURCE = "https://github.com/sjmog/min"         # where install.sh builds it from; not on PyPI yet
RELEASE = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
CHECK_EVERY_S = 3600


def installed_from() -> tuple[str, str, str] | None:
    """(repository, release, commit) this copy was installed at: release is "" for an install of the repository
    itself, from before releases. None for a source checkout, or an install of a branch or commit, which stays where
    it was put."""
    try:
        record = json.loads(importlib.metadata.distribution(DIST).read_text("direct_url.json") or "{}")
    except (importlib.metadata.PackageNotFoundError, ValueError):
        return None
    vcs = record.get("vcs_info") or {}
    release = vcs.get("requested_revision") or ""
    return (record["url"], release, vcs["commit_id"]) if vcs.get("commit_id") and (not release or RELEASE.fullmatch(release)) else None


def checkout() -> Path | None:
    """The source this min runs from, when it is a checkout (`uv run min`, an editable install): saving a change to
    it is the update."""
    here = Path(__file__).resolve().parent
    return here if (here.parents[1] / "pyproject.toml").is_file() and installed_from() is None else None


def stamp(source: Path) -> float:
    return max((f.stat().st_mtime for f in source.rglob("*") if f.suffix in (".py", ".md")), default=0.0)


def imports() -> bool:
    """Whether the source as saved now starts: a file half written must not end the session."""
    try:
        return subprocess.run([sys.executable, "-c", "import min.cli, min.ui"], timeout=60,
                              capture_output=True, stdin=subprocess.DEVNULL).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def newest_release(repository: str) -> str | None:
    try:
        out = subprocess.run(["git", "ls-remote", "--tags", "--refs", repository, "v*"], text=True, timeout=60,
                             **away())
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = [m for m in (RELEASE.fullmatch(line.rsplit("refs/tags/", 1)[-1]) for line in out.stdout.splitlines()) if m]
    best = max(found, key=lambda m: tuple(map(int, m.groups())), default=None)
    return best.group(0) if out.returncode == 0 and best else None


def installer() -> list[str] | None:
    """The command that installs a release (`git+<repository>@<release>`, added to it) over this installation, with
    what installed it; None for a source checkout."""
    import min as min_package     # the name alone would hide the built-in min()
    if "site-packages" not in Path(min_package.__file__).resolve().parts:
        return None
    if (Path(sys.prefix) / "uv-receipt.toml").exists():
        return ["uv", "tool", "install", "--python", f"{sys.version_info[0]}.{sys.version_info[1]}"]
    if (Path(sys.prefix) / "pipx_metadata.json").exists():
        return ["pipx", "install", "--force"]
    return [sys.executable, "-m", "pip", "install", "--force-reinstall"]


def newer_than(running: str) -> str | None:
    """A newer release of min than the *running* commit, installed by now: by another min window, or here. None when
    there is none: already the newest, not installed from a release, offline, or the install failed."""
    source = installed_from()
    if source is None:
        return None
    repository, release, installed = source
    if installed == running:
        newest, install = newest_release(repository), installer()
        if install and newest and newest != release:
            try:
                subprocess.run([*install, f"git+{repository}@{newest}"], timeout=600, **away())
            except (OSError, subprocess.TimeoutExpired):
                return None
        installed = (installed_from() or source)[2]
    return installed if installed != running else None


def away() -> dict[str, Any]:
    """Away from the folder min works in, whose own git config (url.*.insteadOf, hooks) is not to be run."""
    return {"cwd": tempfile.gettempdir(), "stdin": subprocess.DEVNULL, "capture_output": True,
            "env": {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_TERMINAL_PROMPT": "0"}}
