"""Loopback-only opaque bundle relay. Use an authenticated SSH tunnel."""
import argparse
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, jsonify, request, Response
from device_sync import MAGIC, LIMIT

TOKEN_PATH = Path(__file__).resolve().parent / "data" / "relay.token"
DB_PATH = TOKEN_PATH.with_name("relay.sqlite3")
DIGEST = re.compile(r"[0-9a-f]{64}")


def valid_bundle(blob):
    return isinstance(blob, bytes) and len(MAGIC)+44 <= len(blob) <= LIMIT and blob.startswith(MAGIC)


def create_app(db_path, token):
    if not isinstance(token, str) or not DIGEST.fullmatch(token):
        raise ValueError("A generated 64-character relay token is required.")
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = LIMIT

    def connect():
        conn = sqlite3.connect(path, timeout=5)
        return conn

    with closing(connect()) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS slot (id INTEGER PRIMARY KEY CHECK(id=1), digest TEXT NOT NULL, blob BLOB NOT NULL)")

    @app.before_request
    def authenticate():
        supplied = request.headers.get("Authorization", "")
        if not hmac.compare_digest(supplied.encode("utf-8"), ("Bearer "+token).encode("ascii")):
            return jsonify(error="Unauthorized"), 401

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(sqlite3.Error)
    def storage_error(_error):
        return jsonify(error="Relay storage unavailable"), 503

    @app.get("/v1/status")
    def status():
        with closing(connect()) as conn:
            row = conn.execute("SELECT digest,length(blob) FROM slot WHERE id=1").fetchone()
        return jsonify(digest=row[0] if row else None, size=row[1] if row else 0)

    @app.put("/v1/bundle")
    def publish():
        expected = request.headers.get("X-Expected-Digest", "")
        if expected != "empty" and not DIGEST.fullmatch(expected):
            return jsonify(error="Expected digest required"), 400
        if request.mimetype != "application/octet-stream" or request.content_length is None:
            return jsonify(error="Binary body with length required"), 400
        blob = request.get_data(cache=False)
        if not valid_bundle(blob):
            return jsonify(error="Invalid bundle envelope"), 400
        digest = hashlib.sha256(blob).hexdigest()
        with closing(connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT digest FROM slot WHERE id=1").fetchone()
            current = row[0] if row else "empty"
            if expected != current:
                return jsonify(error="Mailbox changed", digest=row[0] if row else None), 409
            conn.execute("INSERT INTO slot VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET digest=excluded.digest,blob=excluded.blob", (digest,blob))
        return jsonify(digest=digest, size=len(blob))

    @app.get("/v1/bundle/<digest>")
    def download(digest):
        if not DIGEST.fullmatch(digest):
            return jsonify(error="Invalid digest"), 400
        with closing(connect()) as conn:
            row = conn.execute("SELECT digest,blob FROM slot WHERE id=1").fetchone()
        if not row:
            return jsonify(error="Mailbox empty"), 404
        if row[0] != digest:
            return jsonify(error="Mailbox changed"), 409
        if hashlib.sha256(row[1]).hexdigest() != digest:
            return jsonify(error="Bundle integrity failure"), 503
        return Response(row[1], mimetype="application/octet-stream")

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init-token","serve"))
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 to 65535.")
    if args.action == "init-token":
        TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(TOKEN_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as out:
            out.write(secrets.token_hex(32)+"\n")
        print("Token created in data/relay.token. Protect the file and copy its value privately.")
        return
    from waitress import serve
    token = TOKEN_PATH.read_text(encoding="ascii").strip()
    serve(create_app(DB_PATH,token), host="127.0.0.1", port=args.port,
          threads=2, max_request_body_size=LIMIT, connection_limit=32, channel_timeout=30)


if __name__ == "__main__":
    main()
