"""A second process on a busy session must not write to it (it once replaced a live transcript with an empty one)."""
from __future__ import annotations

import fcntl
import os
import subprocess
import sys

import pytest

from fake_providers import FakeChat
from fakes import make_session


@pytest.mark.parametrize("standalone", [False, True], ids=["package", "standalone"])
def test_a_busy_session_is_left_untouched(tmp_path, standalone):
    srv = FakeChat([("json", {"content": "ok"})])
    try:
        h = make_session(tmp_path, srv.url + "/v1", provider="openai-chat", stream=False)
        state = h / ".state"
        state.mkdir(exist_ok=True)
        (h / "transcript.json").write_text('{"items": [{"role": "user", "content": "live"}]}', encoding="utf-8")
        (state / "meta.json").write_text('{"turn": 7}', encoding="utf-8")
        before = {p: p.read_bytes() for p in (h / "transcript.json", state / "meta.json")}
        with open(state / "session.lock", "a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)        # the live process
            if standalone:
                cmd = [sys.executable, "-I", str(h / "src" / "agent.py")]
            else:
                cmd = [sys.executable, "-c", "import sys; from min.runtime import agent; sys.exit(agent.main())"]
            result = subprocess.run(cmd, env={**os.environ, "MIN_SESSION": str(h)},
                                    capture_output=True, text=True, timeout=20)
        assert result.returncode == 1 and "already running" in result.stderr
        assert {p: p.read_bytes() for p in before} == before
        assert not (state / "last_error.txt").exists()
    finally:
        srv.close()
