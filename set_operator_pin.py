"""Local administrator utility. Stop JARVIS before running; no network calls."""
import getpass
import os
import re
from pathlib import Path
import operator_auth as auth


def main():
    os.chdir(Path(__file__).resolve().parent)
    data = auth.load_operator_auth()
    accounts = data['operators']
    first_run = not os.path.exists(auth.AUTH_FILE) and not accounts
    if first_run:
        name = input('Create local owner account name: ').strip().lower()
        if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{1,39}', name):
            raise SystemExit('Use 2–40 letters, digits, underscores or hyphens.')
    else:
        print('Local operator accounts: ' + ', '.join(accounts))
        name = input('Account to update: ').strip().casefold()
        if name not in accounts:
            raise SystemExit('Unknown account. Nothing changed.')
    pin = getpass.getpass('New PIN/passphrase (at least 8 characters): ')
    confirm = getpass.getpass('Confirm new PIN/passphrase: ')
    if pin != confirm or len(pin)<8 or len(pin)>128 or len(set(pin))<3 or pin.isspace():
        raise SystemExit('PIN/passphrase did not match or was too weak. Nothing changed.')
    if first_run:
        from identity_manager import add_identity
        add_identity(name, 'owner')
        accounts[name] = {'name': name, 'role': 'owner'}
    accounts[name]['pin_hash'] = auth._secure_pin_hash(pin)
    auth.save_operator_auth(data)
    sessions = auth._load_sessions()
    actual_name = str(accounts[name].get('name') or name).casefold()
    sessions['sessions'] = [s for s in sessions.get('sessions',[]) if str(s.get('name','')).casefold() != actual_name]
    auth._save_sessions(sessions)
    print('Credentials updated and existing sessions for this account revoked. Restart JARVIS and sign in.')


if __name__ == '__main__':
    main()
