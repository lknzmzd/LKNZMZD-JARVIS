from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
import hmac
import sqlite3
from jarvis.auth.auth_session_store import SessionStore, SessionCapacity
from typing import Any, Dict, List, Optional

from identity_manager import get_identity, list_identities, get_identity_role
from session_manager import start_user_session
from events import emit_event

DATA_DIR = "data"
AUTH_FILE = os.path.join(DATA_DIR, "operators_auth.json")
SESSION_DB = os.path.join(DATA_DIR, "auth_sessions.sqlite3")
# Legacy operator_sessions.json is intentionally never read in RC3.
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


def _session_store():
    return SessionStore(SESSION_DB)


def _credential_tag(account):
    stored=account.get("pin_hash") if isinstance(account,dict) else None
    if not isinstance(stored,str) or not stored.startswith("pbkdf2_sha256$"):
        return None
    return hashlib.sha256(stored.encode("utf-8")).hexdigest()


def _valid_row(row, accounts):
    current=accounts.get(row["owner"])
    tag=_credential_tag(current)
    return bool(tag and hmac.compare_digest(tag,row["credential_tag"])
                and str(current.get("name") or row["owner"]).strip().lower()==row["owner"]
                and get_identity_role(row["name"])==row["role"]
                and row["role"] in ("owner","admin","resident","guest","temporary_visitor"))


def _public_session(row, token=None):
    value={k:row[k] for k in ("name","role","created_at","created_at_iso","expires_at")}
    value["status"]="active"
    if token is not None:
        value["token"]=token
    return value


def revoke_operator_sessions(name):
    return _session_store().revoke_owner(str(name).strip().lower())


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
    tag = _credential_tag(acct)
    current = load_operator_auth().get('operators',{}).get(key)
    if tag is None or tag != _credential_tag(current) or get_identity_role(name) != role:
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
    _session_store().issue(session,key,tag)
    start_user_session(session['name'], source='auth_login')
    emit_event('operator.login', {'name': session['name'], 'role': session['role']}, source='dashboard')
    return session


def get_session(token: str) -> Optional[Dict[str, Any]]:
    try:
        store=_session_store()
        row=store.lookup(token,_now_ts())
        if row is None:
            return None
        if not _valid_row(row,load_operator_auth().get("operators",{})):
            store.revoke_digest(row["token_digest"])
            return None
        return _public_session(row,token)
    except (sqlite3.Error,OSError,ValueError,TypeError,KeyError,AttributeError):
        # A storage or identity failure must not grant access.
        return None


def logout_operator(token: str) -> bool:
    session=get_session(token)
    if not session:
        return False
    if not _session_store().revoke(token):
        return False
    emit_event("operator.logout",{"name":session["name"]},source="dashboard")
    return True


def session_summary() -> Dict[str, Any]:
    try:
        store=_session_store()
        accounts=load_operator_auth().get("operators",{})
        active=[]
        for row in store.active(_now_ts()):
            if _valid_row(row,accounts):
                active.append(_public_session(row))
            else:
                store.revoke_digest(row["token_digest"])
        return {"count":len(active),"items":active[:10],"available":True}
    except (sqlite3.Error,OSError,ValueError,TypeError,KeyError,AttributeError):
        return {"count":0,"items":[],"available":False}
