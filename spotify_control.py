"""Spotify integration for Jarvis dashboard.

This module uses Spotify's OAuth Authorization Code flow from the local Flask
server. It stores refresh/access tokens locally in data/spotify_tokens.json.

Environment variables:
  SPOTIFY_CLIENT_ID
  SPOTIFY_CLIENT_SECRET
  SPOTIFY_REDIRECT_URI=http://127.0.0.1:5000/api/spotify/callback
  SPOTIFY_MARKET=US
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import secrets
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
TOKEN_FILE = DATA_DIR / "spotify_tokens.json"
AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_BASE = "https://api.spotify.com/v1"

SCOPES = [
    "user-read-playback-state",
    "user-read-currently-playing",
    "user-modify-playback-state",
]


def _now() -> int:
    return int(time.time())


def _env(name: str, default: str = "") -> str:
    return str(os.getenv(name, default) or "").strip()


def spotify_config() -> dict[str, Any]:
    client_id = _env("SPOTIFY_CLIENT_ID")
    client_secret = _env("SPOTIFY_CLIENT_SECRET")
    redirect_uri = _env("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:5000/api/spotify/callback")
    missing = [name for name, value in {
        "SPOTIFY_CLIENT_ID": client_id,
        "SPOTIFY_CLIENT_SECRET": client_secret,
        "SPOTIFY_REDIRECT_URI": redirect_uri,
    }.items() if not value]
    return {
        "configured": len(missing) == 0,
        "missing": missing,
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "market": _env("SPOTIFY_MARKET", "US"),
        "scopes": SCOPES,
    }


def _read_token_file() -> dict[str, Any]:
    try:
        if TOKEN_FILE.exists():
            data = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}
    return {}


def _write_token_file(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def clear_spotify_tokens() -> dict[str, Any]:
    if TOKEN_FILE.exists():
        TOKEN_FILE.unlink()
    return {"ok": True, "authenticated": False}


def _auth_header() -> dict[str, str]:
    cfg = spotify_config()
    raw = f"{cfg['client_id']}:{_env('SPOTIFY_CLIENT_SECRET')}".encode("utf-8")
    return {"Authorization": "Basic " + base64.b64encode(raw).decode("ascii")}


def spotify_auth_url() -> dict[str, Any]:
    cfg = spotify_config()
    if not cfg["configured"]:
        return {"ok": False, "configured": False, "missing": cfg["missing"], "auth_url": None}
    state = secrets.token_urlsafe(24)
    token_data = _read_token_file()
    token_data["oauth_state"] = state
    token_data["state_created_at"] = _now()
    _write_token_file(token_data)
    params = {
        "response_type": "code",
        "client_id": cfg["client_id"],
        "scope": " ".join(SCOPES),
        "redirect_uri": cfg["redirect_uri"],
        "state": state,
        "show_dialog": "false",
    }
    return {"ok": True, "configured": True, "auth_url": AUTH_URL + "?" + urllib.parse.urlencode(params), "redirect_uri": cfg["redirect_uri"]}


def handle_spotify_callback(code: str, state: str | None = None) -> dict[str, Any]:
    cfg = spotify_config()
    if not cfg["configured"]:
        return {"ok": False, "error": "Spotify is not configured.", "missing": cfg["missing"]}
    saved = _read_token_file()
    expected_state = str(saved.get("oauth_state", ""))
    if expected_state and state and state != expected_state:
        return {"ok": False, "error": "Spotify OAuth state mismatch. Try connecting again."}
    try:
        with httpx.Client(timeout=20) as client:
            response = client.post(
                TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": cfg["redirect_uri"],
                },
                headers={**_auth_header(), "Content-Type": "application/x-www-form-urlencoded"},
            )
        payload = response.json()
        if response.status_code >= 400:
            return {"ok": False, "error": payload.get("error_description") or payload.get("error") or response.text}
        token_data = {
            "access_token": payload.get("access_token"),
            "refresh_token": payload.get("refresh_token") or saved.get("refresh_token"),
            "token_type": payload.get("token_type", "Bearer"),
            "scope": payload.get("scope", " ".join(SCOPES)),
            "expires_in": payload.get("expires_in", 3600),
            "expires_at": _now() + int(payload.get("expires_in", 3600)),
            "connected_at": _now(),
        }
        _write_token_file(token_data)
        return {"ok": True, "authenticated": True, "scope": token_data["scope"], "expires_at": token_data["expires_at"]}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _token_needs_refresh(token_data: dict[str, Any]) -> bool:
    return bool(token_data.get("refresh_token")) and int(token_data.get("expires_at", 0)) <= _now() + 90


def _refresh_token(token_data: dict[str, Any]) -> dict[str, Any]:
    refresh_token = token_data.get("refresh_token")
    if not refresh_token:
        return token_data
    try:
        with httpx.Client(timeout=20) as client:
            response = client.post(
                TOKEN_URL,
                data={"grant_type": "refresh_token", "refresh_token": refresh_token},
                headers={**_auth_header(), "Content-Type": "application/x-www-form-urlencoded"},
            )
        payload = response.json()
        if response.status_code >= 400:
            token_data["last_refresh_error"] = payload.get("error_description") or payload.get("error") or response.text
            _write_token_file(token_data)
            return token_data
        token_data.update({
            "access_token": payload.get("access_token"),
            "refresh_token": payload.get("refresh_token") or refresh_token,
            "token_type": payload.get("token_type", "Bearer"),
            "scope": payload.get("scope", token_data.get("scope", " ".join(SCOPES))),
            "expires_in": payload.get("expires_in", 3600),
            "expires_at": _now() + int(payload.get("expires_in", 3600)),
            "refreshed_at": _now(),
        })
        token_data.pop("last_refresh_error", None)
        _write_token_file(token_data)
    except Exception as exc:
        token_data["last_refresh_error"] = str(exc)
        _write_token_file(token_data)
    return token_data


def _get_valid_token() -> tuple[str | None, dict[str, Any]]:
    token_data = _read_token_file()
    if _token_needs_refresh(token_data):
        token_data = _refresh_token(token_data)
    return token_data.get("access_token"), token_data


def _spotify_request(method: str, path: str, **kwargs) -> tuple[int, Any]:
    token, token_data = _get_valid_token()
    if not token:
        return 401, {"error": "Spotify is not connected. Open /api/spotify/login first."}
    url = API_BASE + path
    headers = kwargs.pop("headers", {}) or {}
    headers["Authorization"] = f"Bearer {token}"
    try:
        with httpx.Client(timeout=20) as client:
            response = client.request(method, url, headers=headers, **kwargs)
            if response.status_code == 401 and token_data.get("refresh_token"):
                token_data = _refresh_token(token_data)
                token = token_data.get("access_token")
                headers["Authorization"] = f"Bearer {token}"
                response = client.request(method, url, headers=headers, **kwargs)
        if response.status_code == 204:
            return response.status_code, {}
        try:
            return response.status_code, response.json()
        except Exception:
            return response.status_code, {"raw": response.text}
    except Exception as exc:
        return 0, {"error": str(exc)}


def _track_from_playback(playback: dict[str, Any] | None) -> dict[str, Any] | None:
    if not playback or not isinstance(playback, dict):
        return None
    item = playback.get("item") or {}
    if not isinstance(item, dict) or not item:
        return None
    artists = item.get("artists") or []
    artist_names = [a.get("name", "") for a in artists if isinstance(a, dict) and a.get("name")]
    album = item.get("album") or {}
    images = album.get("images") or [] if isinstance(album, dict) else []
    return {
        "id": item.get("id"),
        "uri": item.get("uri"),
        "name": item.get("name"),
        "artists": artist_names,
        "album": album.get("name") if isinstance(album, dict) else None,
        "image": images[0].get("url") if images and isinstance(images[0], dict) else None,
        "duration_ms": item.get("duration_ms") or playback.get("duration_ms"),
        "progress_ms": playback.get("progress_ms") or 0,
    }


def _visualizer_from_playback(playback: dict[str, Any] | None) -> dict[str, Any]:
    track = _track_from_playback(playback)
    is_playing = bool(playback and playback.get("is_playing"))
    progress = int((playback or {}).get("progress_ms") or 0)
    duration = int((track or {}).get("duration_ms") or 1)
    seed_text = ((track or {}).get("id") or (track or {}).get("name") or "jarvis")
    seed = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:8], 16)
    base_bpm = 86 + seed % 72
    phase = (progress / 1000.0) * (base_bpm / 60.0) * math.tau
    pulse = (math.sin(phase) + 1.0) / 2.0
    shimmer = (math.sin(phase * 2.7 + (seed % 17)) + 1.0) / 2.0
    if is_playing:
        power = max(0.18, min(1.0, 0.28 + pulse * 0.52 + shimmer * 0.20))
    else:
        power = 0.10
    bars = []
    for index in range(16):
        value = 0.18 + (math.sin(phase + index * 0.82 + (seed % 11)) + 1.0) * 0.35
        value += ((seed >> (index % 12)) & 3) * 0.035
        bars.append(round(min(1.0, value if is_playing else value * 0.28), 3))
    return {
        "is_playing": is_playing,
        "power": round(power, 3),
        "tempo_hint": base_bpm,
        "phase": round((progress / max(duration, 1)), 4),
        "bars": bars,
    }


def spotify_status() -> dict[str, Any]:
    cfg = spotify_config()
    token, token_data = _get_valid_token()
    authenticated = bool(token)
    result: dict[str, Any] = {
        "configured": cfg["configured"],
        "missing": cfg["missing"],
        "authenticated": authenticated,
        "redirect_uri": cfg["redirect_uri"],
        "premium_required_for_playback_control": True,
        "playback": None,
        "devices": [],
        "track": None,
        "visualizer": _visualizer_from_playback(None),
        "last_refresh_error": token_data.get("last_refresh_error"),
    }
    if not authenticated:
        return result
    playback_status, playback = _spotify_request("GET", "/me/player")
    devices_status, devices_payload = _spotify_request("GET", "/me/player/devices")
    if playback_status == 200 and isinstance(playback, dict):
        result["playback"] = playback
        result["track"] = _track_from_playback(playback)
        result["visualizer"] = _visualizer_from_playback(playback)
    elif playback_status in {204, 404}:
        result["playback_note"] = "No active Spotify playback device. Open Spotify on this computer or phone and press play once."
    else:
        result["playback_error"] = playback
    if devices_status == 200 and isinstance(devices_payload, dict):
        result["devices"] = devices_payload.get("devices", [])
    else:
        result["devices_error"] = devices_payload
    return result


def spotify_devices() -> dict[str, Any]:
    status, data = _spotify_request("GET", "/me/player/devices")
    return {"ok": status < 400 and status != 0, "status": status, "devices": data.get("devices", []) if isinstance(data, dict) else [], "raw": data}


def _active_device_id() -> str | None:
    devices = spotify_devices().get("devices", [])
    if not isinstance(devices, list):
        return None
    active = [d for d in devices if isinstance(d, dict) and d.get("is_active")]
    if active:
        return active[0].get("id")
    available = [d for d in devices if isinstance(d, dict) and not d.get("is_restricted")]
    if available:
        return available[0].get("id")
    return None


def search_spotify_track(query: str) -> dict[str, Any]:
    params = {"q": query, "type": "track", "limit": 1}
    market = spotify_config().get("market")
    if market:
        params["market"] = market
    status, data = _spotify_request("GET", "/search", params=params)
    if status >= 400 or status == 0:
        return {"ok": False, "status": status, "error": data}
    items = (((data or {}).get("tracks") or {}).get("items") or []) if isinstance(data, dict) else []
    if not items:
        return {"ok": False, "status": status, "error": f"No Spotify track found for: {query}"}
    item = items[0]
    artists = ", ".join(a.get("name", "") for a in item.get("artists", []) if isinstance(a, dict))
    return {"ok": True, "track": {"name": item.get("name"), "artists": artists, "uri": item.get("uri"), "id": item.get("id")}, "raw": item}


def open_spotify_search(query: str = "") -> dict[str, Any]:
    query = query.strip()
    urls = []
    if query:
        urls = [
            f"spotify:search:{urllib.parse.quote(query)}",
            f"https://open.spotify.com/search/{urllib.parse.quote(query, safe='')}",
        ]
    else:
        urls = ["spotify:", "https://open.spotify.com/"]
    opened = False
    for url in urls:
        try:
            opened = bool(webbrowser.open(url)) or opened
        except Exception:
            pass
    return {"ok": opened, "query": query, "fallback": True, "message": "Opened Spotify search/app." if opened else "Could not open Spotify on this system."}


def play_spotify_query(query: str = "") -> dict[str, Any]:
    query = query.strip()
    cfg = spotify_config()
    token, _ = _get_valid_token()
    if not cfg["configured"]:
        fallback = open_spotify_search(query)
        fallback.update({"configured": False, "direct_control": False, "message": "Spotify API is not configured. I opened Spotify/search as a fallback."})
        return fallback
    if not token:
        auth = spotify_auth_url()
        return {
            "ok": False,
            "configured": True,
            "authenticated": False,
            "direct_control": False,
            "auth_url": auth.get("auth_url"),
            "message": "Spotify API is configured but not connected. Open the Spotify LINK button or /api/spotify/login, then try again.",
        }
    device_id = _active_device_id()
    params = {"device_id": device_id} if device_id else None
    payload: dict[str, Any] = {}
    track_summary = None
    if query:
        found = search_spotify_track(query)
        if not found.get("ok"):
            return found
        track_summary = found.get("track")
        payload = {"uris": [track_summary["uri"]]}
    status, data = _spotify_request("PUT", "/me/player/play", params=params, json=payload if payload else None)
    if status in {200, 202, 204}:
        if track_summary:
            return {"ok": True, "direct_control": True, "action": "play", "track": track_summary, "message": f"Playing {track_summary['name']} by {track_summary['artists']} on Spotify."}
        return {"ok": True, "direct_control": True, "action": "resume", "message": "Spotify playback resumed."}
    if status in {403}:
        return {"ok": False, "status": status, "error": data, "message": "Spotify refused playback control. Spotify Premium is required for Web API playback control."}
    if status in {404}:
        opened = open_spotify_search(query)
        return {"ok": False, "status": status, "error": data, "fallback": opened, "message": "No active Spotify device found. I opened Spotify; press play once, then retry the command."}
    return {"ok": False, "status": status, "error": data, "message": "Spotify playback command failed."}


def spotify_control(action: str) -> dict[str, Any]:
    action = action.lower().strip()
    paths = {
        "pause": ("PUT", "/me/player/pause"),
        "resume": ("PUT", "/me/player/play"),
        "play": ("PUT", "/me/player/play"),
        "next": ("POST", "/me/player/next"),
        "previous": ("POST", "/me/player/previous"),
        "prev": ("POST", "/me/player/previous"),
    }
    if action == "stop":
        action = "pause"
    if action not in paths:
        return {"ok": False, "error": f"Unsupported Spotify action: {action}"}
    method, path = paths[action]
    status, data = _spotify_request(method, path)
    return {"ok": status in {200, 202, 204}, "status": status, "action": action, "raw": data, "message": f"Spotify {action} command sent." if status in {200, 202, 204} else "Spotify command failed."}


def spotify_volume(volume_percent: int) -> dict[str, Any]:
    volume = max(0, min(100, int(volume_percent)))
    status, data = _spotify_request("PUT", "/me/player/volume", params={"volume_percent": volume})
    return {"ok": status in {200, 202, 204}, "status": status, "volume_percent": volume, "raw": data}
