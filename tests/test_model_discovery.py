"""Model discovery errors stay safe (no third-party text) and `min models` is bounded by a short timeout."""
from __future__ import annotations

import argparse
import io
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


def test_cli_models_is_bounded_and_reports_a_timeout_safely(monkeypatch, capsys):
    seen = []

    def silent(url, token=None, timeout=60):
        seen.append(timeout)
        raise urllib.error.URLError(TimeoutError(SECRET))

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setattr(auth, "get_json", silent)
    monkeypatch.setattr(auth.Store, "has_login", lambda self: False)
    import min.session as session
    monkeypatch.setattr(session, "load_settings", lambda: {"provider": "openai-chat", "api_base": "http://127.0.0.1:9/v1",
                                                           "api_key_env": "OPENAI_API_KEY"})
    monkeypatch.setattr(session, "gateway", lambda: None)
    assert cli.cmd_models(argparse.Namespace(provider=None, sync=False, catalog_url=None)) == 1
    err = capsys.readouterr().err
    assert seen == [5] and "timed out" in err and SECRET not in err
