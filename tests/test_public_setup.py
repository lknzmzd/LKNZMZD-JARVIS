"""Public edition: no default login; local setup required."""
from unittest.mock import patch
import operator_auth as auth
import set_operator_pin as setup


def test_first_owner_created_locally(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # The utility deliberately changes to its own directory; redirect this in tests.
    monkeypatch.setattr(setup, '__file__', str(tmp_path / 'set_operator_pin.py'))
    assert auth.list_operator_accounts() == []
    assert auth.login_operator('owner', 'any') is None
    with patch('builtins.input', return_value='owner'), patch('getpass.getpass', return_value='Synthetic-test-passphrase-42'):
        setup.main()
    assert auth.list_operator_accounts()[0]['role'] == 'owner'
    with patch.object(auth, 'emit_event'), patch.object(auth, 'start_user_session'):
        assert auth.login_operator('owner', 'wrong') is None
        assert auth.login_operator('owner', 'Synthetic-test-passphrase-42')['role'] == 'owner'


def test_legacy_and_unconfigured_identity_cannot_log_in(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from identity_manager import add_identity
    add_identity('example', 'guest')
    assert auth.load_operator_auth()['operators']['example']['pin_hash'] is None
    with patch.object(auth, 'emit_event'):
        assert auth.login_operator('example', '0000') is None
        data = auth.load_operator_auth()
        data['operators']['example']['pin_hash'] = auth._hash_pin('legacy-test')
        auth.save_operator_auth(data)
        assert auth.login_operator('example', 'legacy-test') is None


def test_active_roles_and_session_role_revalidation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from identity_manager import add_identity, set_identity_role, deactivate_identity
    name = 'resident-test'
    pin = 'Synthetic-resident-passphrase-42'
    add_identity(name, 'resident')
    data = auth.load_operator_auth()
    data['operators'][name]['pin_hash'] = auth._secure_pin_hash(pin)
    auth.save_operator_auth(data)
    with patch.object(auth, 'emit_event'), patch.object(auth, 'start_user_session'):
        session = auth.login_operator(name, pin)
        assert session and session['role'] == 'resident'
        assert auth.get_session(session['token'])
        set_identity_role(name, 'temporary_visitor')
        assert auth.get_session(session['token']) is None
        new = auth.login_operator(name, pin)
        assert new and new['role'] == 'temporary_visitor'
        deactivate_identity(name)
        assert auth.get_session(new['token']) is None
        assert auth.login_operator(name, pin) is None
