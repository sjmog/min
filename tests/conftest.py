import os

import pytest

# the tests run from the checkout: min must not reload itself because a file of it was saved meanwhile
os.environ["MIN_RELOAD"] = "0"


def _quick_shutdown_servers():
    # Every fake API server runs serve_forever, whose shutdown() waits for the next 0.5 s poll; across hundreds of
    # tests that waiting was most of the suite's time. A short poll lets a finished test move on at once.
    import socketserver
    serve = socketserver.BaseServer.serve_forever

    def serve_forever(self, poll_interval=0.01):
        serve(self, poll_interval)
    socketserver.BaseServer.serve_forever = serve_forever


_quick_shutdown_servers()


def pytest_sessionstart(session):
    # A shell without job control starts a background job (`pytest &`) with SIGINT ignored, and every process the
    # tests start would inherit that: the tests that interrupt one would then wait for an exit that never comes.
    import signal
    if signal.getsignal(signal.SIGINT) is signal.SIG_IGN:
        signal.signal(signal.SIGINT, signal.default_int_handler)


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """Never read or write the real ~/.min (a real sign-in must not reach the fake servers)."""
    home = tmp_path / "min-home"
    monkeypatch.setenv("MIN_HOME", str(home))
    monkeypatch.delenv("MIN_AUTH_BASE", raising=False)
    # a test run from inside a min session must never drive that live session (it once overwrote its transcript)
    monkeypatch.delenv("MIN_SESSION", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)      # tests talk to fake servers only
    # naming a session takes a model call of its own, which scripted fake servers do not expect; tests of it turn it on
    monkeypatch.setattr("min.session.auto_titles", lambda: False)
    # nor a model list fetched ahead of a picker (the tests of it turn it on); each test starts with none kept
    monkeypatch.setattr("min.ui.WARM", False)
    monkeypatch.setattr("min.ui._models_seen", {})
    return home
