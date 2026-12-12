from __future__ import annotations

try:
    from flask_sock import Sock  # type: ignore
except Exception:  # pragma: no cover
    Sock = None


def sock_is_available() -> bool:
    return Sock is not None
