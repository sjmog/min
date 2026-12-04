"""Saved model connections: switching provider keeps the last one's settings, to come back to."""
from __future__ import annotations

from copy import deepcopy
from typing import Any
import urllib.error
import uuid

from min import session
from min.runtime import auth, providers


def require(condition: Any, message: str) -> None:
    if not condition:
        raise ValueError(message)


def config_of(settings: dict) -> dict:
    return {k: deepcopy(settings[k]) for k in session.CONNECTION_SETTINGS if k in settings}


def label(config: dict) -> str:
    if config.get("gateway"):
        return "Gateway"
    for spec in session.SERVICES.values():
        if identity(config)[:3] == identity(spec)[:3]:
            return spec["label"]
    return "Current connection"


def identity(config: dict) -> tuple:
    name = config.get("provider") or providers.RESPONSES
    prov = providers.get(name)
    base = str(config.get("api_base") or prov.api_base).rstrip("/")
    mode = config.get("auth") or "auto"
    if mode == "auto" and (name != providers.RESPONSES or base != prov.api_base.rstrip("/")):
        mode = "api_key"
    return (name, base, config.get("api_key_env") or prov.api_key_env, mode,
            config.get("gateway"))


def materialize(settings: dict) -> dict:
    """The settings with the current connection saved as a profile, when it is not one yet."""
    data = deepcopy(settings)
    profiles = data.setdefault("connections", {})
    require(isinstance(profiles, dict) and len(profiles) <= 100, "Invalid connection profiles.")
    require(all(isinstance(cid, str) and isinstance(p, dict) and isinstance(p.get("name"), str)
                and isinstance(p.get("config"), dict) for cid, p in profiles.items()),
            "Each saved connection needs an ID, a name and a configuration object.")
    cid = data.get("active_connection")
    if not cid or cid not in profiles:
        require(len(profiles) < 100, "Choose an active connection in config.json before adding another.")
        cid = "current" if "current" not in profiles else uuid.uuid4().hex[:12]
        profiles[cid] = {"name": label(config_of(data)), "config": config_of(data)}
        data["active_connection"] = cid
    session.sync_connection(data)
    return data


def activate(data: dict, cid: str) -> None:
    session.sync_connection(data)
    for key in session.CONNECTION_SETTINGS:
        data.pop(key, None)
    data.update(deepcopy(data["connections"][cid]["config"]))
    data.setdefault("provider", providers.RESPONSES)
    data["active_connection"] = cid


def switch_provider(settings: dict, name: str, extra: dict) -> tuple[dict, list[str]]:
    data = materialize(settings)
    config = {"provider": name, **{k: v for k, v in extra.items() if v is not None}}
    changed = identity(config) != identity(config_of(data))
    dropped = [k for k in session.PROVIDER_SETTINGS if k in data and k not in extra] if changed else []
    found = next((cid for cid, p in data["connections"].items()
                  if identity(p["config"]) == identity(config)), None)
    if found:
        activate(data, found)
    else:
        cid = uuid.uuid4().hex[:12]
        data["connections"][cid] = {"name": label(config), "config": config}
        activate(data, cid)
    return data, dropped


class DiscoveryGuidance(LookupError):
    """min's own model-discovery advice, rather than an untrusted service error."""


def discovery_error(exc: Exception) -> tuple[str, str]:
    if isinstance(exc, DiscoveryGuidance):
        return "credentials", str(exc)
    # Only known categories and numeric status codes leave the server: third-party text can contain credentials.
    status = exc.code if isinstance(exc, urllib.error.HTTPError) else getattr(exc, "status_code", None)
    if type(status) is int:
        if status == 401:
            return "unauthorized", "Authentication failed (HTTP 401). Check the API key or sign in again."
        if status == 403:
            return "forbidden", "Access denied (HTTP 403). Check this credential's permissions."
        if status in (404, 405):
            return "unsupported", (f"Model list endpoint not found or unsupported (HTTP {status}). "
                                   "Check the address; a model ID can still be entered manually.")
        if status in (408, 504):
            return "timeout", "Connection check timed out. Try again later."
        return "http", f"The service could not list models (HTTP {status}). Try again later."
    reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
    if isinstance(reason, TimeoutError) or type(reason).__name__ == "APITimeoutError":
        return "timeout", "Connection check timed out. Try again later."
    if isinstance(exc, (auth.NeedLogin, LookupError)):
        return "credentials", "Credentials are unavailable. Check the key variable or sign in again."
    if isinstance(exc, auth.AuthError):
        return "signin", "Could not refresh the sign-in. Check the network or sign in again."
    if isinstance(exc, (urllib.error.URLError, ConnectionError, OSError)) or type(exc).__name__ == "APIConnectionError":
        return "network", "Could not reach the service. Check the address, network and TLS certificates."
    return "unknown", ("Could not load models. This service may not support model discovery; "
                       "a model ID can still be entered manually.")
