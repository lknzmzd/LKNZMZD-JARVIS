"""Local dashboard perimeter; shared legacy API is owner/admin only."""
import ipaddress
import re
from flask import request, jsonify

HOSTS = re.compile(r"(?:127\.0\.0\.1|localhost)(?::[0-9]{1,5})?\Z", re.I)
PUBLIC = {("GET", "home"), ("GET", "static"), ("GET", "api_auth_operators"),
          ("POST", "api_auth_login")}
PERSONAL = {"api_release_info", "api_personal_conversations", "api_conversation_turns",
            "api_personal_facts", "api_personal_fact", "api_personal_fact_review", "api_personal_plans", "api_personal_tasks",
            "api_personal_search", "api_personal_briefing", "api_personal_proactive"}


def install_boundary(app, verify):
    @app.before_request
    def enforce_boundary():
        def deny(message, status):
            return jsonify(ok=False, error=message), status
        try:
            local = ipaddress.ip_address(request.remote_addr or "").is_loopback
        except ValueError:
            local = False
        host = request.headers.get("Host", "")
        if not local or not HOSTS.fullmatch(host):
            return deny("Local dashboard only.", 403)
        origin = request.headers.get("Origin")
        if origin is not None and origin.lower() != ("http://" + host).lower():
            return deny("Origin not permitted.", 403)
        endpoint = request.endpoint
        if request.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site") and endpoint not in ("home", "static"):
            return deny("Cross-origin request rejected.", 403)
        if request.path.startswith("/ws/"):
            return deny("WebSocket disabled; use authenticated polling.", 403)
        if endpoint in ("api_spotify_callback", "api_spotify_login", "api_spotify_auth_url"):
            return deny("Spotify account linking temporarily disabled for security review.", 403)
        method = "GET" if request.method == "HEAD" else request.method
        if (method, endpoint) in PUBLIC:
            if endpoint == "api_auth_login" and not request.is_json:
                return deny("JSON login required.", 415)
            return None
        if not request.path.startswith("/api/"):
            return deny("Route unavailable.", 404)
        token = request.headers.get("X-Operator-Token", "").strip()
        session = verify(token) if token and len(token) <= 128 else None
        if not session or not session.get("name"):
            return deny("Sign in required.", 401)
        if endpoint in PERSONAL or endpoint in ("api_auth_session", "api_auth_logout"):
            return None
        if session.get("role") not in ("owner", "admin"):
            return deny("Owner/admin dashboard access required.", 403)
        return None

    @app.after_request
    def boundary_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response
