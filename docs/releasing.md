# Releasing min

min ships as releases: tags `vX.Y.Z` on github.com/sjmog/min. `install.sh` installs the newest one, and every
running min installs it within the hour and goes on in it once it is idle. Merging to `main` reaches nobody until a
release is tagged; a tag cannot be moved or deleted once pushed (the "Protect release tags" ruleset), so what a
release is stays what was tested.

## Checks

A release is a commit on `main`, so it has passed the pull request checks in [ci.yml](../.github/workflows/ci.yml):

- macOS and Linux on Python 3.10 and 3.14: Python lint, offline tests and a Linux wheel build;
- standard-library runtime imports on Python 3.9;
- installation through `install.sh` on Linux.

These checks use fake model providers; they do not need model API credentials. Real-provider compatibility checks
are a separate, optional nightly workflow and are not release gates.

## Platform targets

- CLI: macOS and Linux, including Linux under WSL2. Native Windows: **coming soon**.

## Making a release

1. In a pull request, set the version in both places (`__version__` in `src/freehand/__init__.py` and `VERSION` in
   `src/freehand/runtime/agent.py`) and move the changelog's "Unreleased" entries under it. Merge it.
2. Install `main` on a clean machine and check sign-in, a small task, interrupt/resume and uninstall:
   `FREEHAND_INSTALL_SPEC=git+https://github.com/sjmog/min sh install.sh`.
3. Tag the merge and push the tag: `git tag vX.Y.Z origin/main && git push origin vX.Y.Z`.
