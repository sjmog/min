"""Model discovery errors stay safe (no third-party text) and `min models` is bounded by a short timeout."""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import threading
import time
import urllib.error

import pytest

from min import cli, connections
from min.runtime import auth

SECRET = "sk-leaked-1234 internal-host.example"


@pytest.mark.parametrize("status,kind", [(401, "unauthorized"), (403, "forbidden"), (404, "unsupported"),
                                         (504, "timeout"), (500, "http")])
def test_http_errors_map_to_categories_without_the_body(status, kind):
    exc = urllib.error.HTTPError("http://x/models", status, SECRET, {}, io.BytesIO(SECRET.encode()))
    got, message = connections.discovery_error(exc)
    assert got == kind and SECRET not in message and "sk-" not in message


@pytest.mark.parametrize("exc,kind", [
    (urllib.error.URLError(TimeoutError(SECRET)), "timeout"),
    (urllib.error.URLError(SECRET), "network"),
    (ConnectionError(SECRET), "network"),
    (LookupError(SECRET), "credentials"),
    (RuntimeError(SECRET), "unknown"),
])
def test_untrusted_exception_text_is_never_shown(exc, kind):
    got, message = connections.discovery_error(exc)
    assert got == kind and SECRET not in message


def test_mins_own_guidance_is_shown_as_is():
    assert connections.discovery_error(connections.DiscoveryGuidance("run `min login anthropic`")) == (
        "credentials", "run `min login anthropic`")


@pytest.fixture
def silent_service():
    release = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            release.wait(30)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/v1"
    release.set()
    server.shutdown()
    server.server_close()


def test_cli_models_times_out_quickly_with_a_safe_message(silent_service, monkeypatch, capsys):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setattr(auth.Store, "has_login", lambda self: False)
    import min.session as session
    monkeypatch.setattr(session, "load_settings", lambda: {"provider": "openai-chat", "api_base": silent_service,
                                                           "api_key_env": "OPENAI_API_KEY"})
    monkeypatch.setattr(session, "gateway", lambda: None)
    args = argparse.Namespace(provider=None, sync=False, catalog_url=None)
    start = time.monotonic()
    assert cli.cmd_models(args) == 1
    assert time.monotonic() - start < 15
    assert "timed out" in capsys.readouterr().err
