from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
import hmac
from typing import Any, Dict, List, Optional

from identity_manager import get_identity, list_identities, get_identity_role
from session_manager import start_user_session
from events import emit_event

DATA_DIR = "data"
AUTH_FILE = os.path.join(DATA_DIR, "operators_auth.json")
SESSIONS_FILE = os.path.join(DATA_DIR, "operator_sessions.json")
SESSION_TTL_S = 60 * 60 * 12


def _ensure_data_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _hash_pin(pin: str) -> str:
    return hashlib.sha256(str(pin).encode("utf-8")).hexdigest()


def _secure_pin_hash(pin: str) -> str:
    salt = secrets.token_bytes(16)
    rounds = 600_000
    digest = hashlib.pbkdf2_hmac('sha256', pin.encode('utf-8'), salt, rounds)
    return f'pbkdf2_sha256${rounds}${salt.hex()}${digest.hex()}'


def _verify_pin(pin: str, stored: str) -> bool:
    if not isinstance(stored,str):
        return False
    if not stored.startswith('pbkdf2_sha256$'):
        return hmac.compare_digest(stored,_hash_pin(pin))
    try:
        _, count, salt, digest = stored.split('$')
        rounds = int(count)
        if not 100_000 <= rounds <= 1_000_000:
            return False
        candidate = hashlib.pbkdf2_hmac('sha256', pin.encode('utf-8'), bytes.fromhex(salt), rounds).hex()
        return hmac.compare_digest(candidate,digest)
    except (ValueError,TypeError):
        return False


def _load_json(path: str, default: Any):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, type(default)) else default
    except Exception:
        return default


def _save_json(path: str, data: Any) -> None:
    _ensure_data_dir()
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _default_auth() -> Dict[str, Any]:
    return {
        'operators': {},
        'meta': {'updated_at': None, 'updated_at_iso': None},
    }


def load_operator_auth() -> Dict[str, Any]:
    data = _load_json(AUTH_FILE, _default_auth())
    operators = data.setdefault('operators', {})
    for identity in list_identities(include_inactive=False):
        key = str(identity.get('name', '')).strip().lower()
        if not key:
            continue
        operators.setdefault(key, {
            'name': identity.get('name'),
            'role': identity.get('role', 'unknown'),
            'pin_hash': None,
        })
    return data


def save_operator_auth(data: Dict[str, Any]) -> None:
    data.setdefault('meta', {})
    data['meta']['updated_at'] = _now_ts()
    data['meta']['updated_at_iso'] = _now_iso()
    _save_json(AUTH_FILE, data)


def list_operator_accounts() -> List[Dict[str, Any]]:
    data = load_operator_auth()
    items = []
    for key, item in data.get('operators', {}).items():
        identity = get_identity(item.get('name') or key) or {}
        items.append({
            'name': item.get('name') or key,
            'role': item.get('role') or get_identity_role(item.get('name') or key),
            'notes': identity.get('notes', ''),
        })
    return sorted(items, key=lambda x: (x.get('role', ''), x.get('name', '')))


def _load_sessions() -> Dict[str, Any]:
    return _load_json(SESSIONS_FILE, {'sessions': [], 'meta': {}})


def _save_sessions(data: Dict[str, Any]) -> None:
    data.setdefault('meta', {})
    data['meta']['updated_at'] = _now_ts()
    data['meta']['updated_at_iso'] = _now_iso()
    _save_json(SESSIONS_FILE, data)


def _prune_sessions(data: Dict[str, Any]) -> Dict[str, Any]:
    now = _now_ts()
    data['sessions'] = [s for s in data.get('sessions', []) if float(s.get('expires_at', 0)) > now and s.get('status') == 'active']
    return data


def login_operator(name: str, pin: str) -> Optional[Dict[str, Any]]:
    key = str(name).strip().lower()
    data = load_operator_auth()
    acct = data.get('operators', {}).get(key)
    role = get_identity_role(name)
    if not acct or role not in ('owner','admin','resident','guest','temporary_visitor'):
        return None
    if not str(acct.get('pin_hash') or '').startswith('pbkdf2_sha256$') or not _verify_pin(pin, acct.get('pin_hash')):
        emit_event('operator.login_failed', {'name': name}, source='dashboard', level='warning')
        return None
    token = secrets.token_urlsafe(24)
    session = {
        'token': token,
        'name': acct.get('name') or name,
        'role': role,
        'created_at': _now_ts(),
        'created_at_iso': _now_iso(),
        'expires_at': _now_ts() + SESSION_TTL_S,
        'status': 'active',
    }
    sessions = _prune_sessions(_load_sessions())
    sessions.setdefault('sessions', []).append(session)
    _save_sessions(sessions)
    start_user_session(session['name'], source='auth_login')
    emit_event('operator.login', {'name': session['name'], 'role': session['role']}, source='dashboard')
    return session


def get_session(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    sessions = _prune_sessions(_load_sessions())
    for session in sessions.get('sessions', []):
        if session.get('token') == token:
            role = get_identity_role(session.get('name') or '')
            if role in ('inactive','unknown') or role != session.get('role'):
                return None
            return session
    return None


def logout_operator(token: str) -> bool:
    sessions = _load_sessions()
    changed = False
    for session in sessions.get('sessions', []):
        if session.get('token') == token and session.get('status') == 'active':
            session['status'] = 'closed'
            session['expires_at'] = _now_ts()
            changed = True
            emit_event('operator.logout', {'name': session.get('name')}, source='dashboard')
            break
    if changed:
        _save_sessions(sessions)
    return changed


def session_summary() -> Dict[str, Any]:
    sessions = _prune_sessions(_load_sessions())
    active = sessions.get('sessions', [])
    return {'count': len(active), 'items': [{k:v for k,v in item.items() if k != 'token'} for item in active[-10:]]}
