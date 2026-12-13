"""Manually launched local desktop reminder worker (interactive user session)."""
import argparse
import getpass
import json
import os
import time
from pathlib import Path

from reminder_monitor import ReminderMonitor, AlreadyRunning, StopRequested, INTERVAL

MAX_RUN_SECONDS = 12 * 60 * 60


def authorize(name, pin, *, account, verify, clock=time.monotonic):
    """Do not create a shared dashboard session or retain the PIN."""
    key = name.strip().lower()
    record = account(key)
    if not record or not isinstance(record.get("name"), str):
        raise PermissionError("Local operator unavailable.")
    stored = record.get("pin_hash")
    if not isinstance(stored,str) or not stored.startswith("pbkdf2_sha256$") or not verify(pin,stored):
        raise PermissionError("Local authentication failed.")
    session = {"name": record["name"]}
    deadline = clock()+MAX_RUN_SECONDS

    def valid():
        if clock() >= deadline:
            return False
        current = account(key)
        return bool(current and current.get("name")==session["name"] and current.get("pin_hash")==stored)
    return session,valid


def account(key):
    # Read existing credentials/identity; never write session or presence files.
    from operator_auth import load_operator_auth
    from identity_manager import get_identity
    record = load_operator_auth().get("operators",{}).get(key)
    if not isinstance(record,dict):
        return None
    identity = get_identity(record.get("name") or key)
    if not identity or not identity.get("active",True):
        return None
    return record


def desktop(session, valid, monitor):
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk()
    root.title("JARVIS Reminder Worker")
    root.geometry("390x185")
    root.resizable(False,False)
    box = ttk.Frame(root,padding=16)
    box.pack(fill="both",expand=True)
    label = ttk.Label(box,text="Starting local reminders…",wraplength=350)
    label.pack(anchor="w",pady=(0,12))
    ttk.Label(box,text="Task titles remain private. Open JARVIS Tasks to review.",wraplength=350).pack(anchor="w")
    ttk.Button(box,text="Stop reminder worker",command=root.destroy).pack(anchor="e",pady=12)
    root.protocol("WM_DELETE_WINDOW",root.destroy)

    def notify(count):
        label.configure(text=f"{count} new personal reminder(s) due. Open Tasks to review.")
        root.deiconify()
        root.lift()
        root.attributes("-topmost",True)
        root.after(3000,lambda:root.attributes("-topmost",False))

    def poll():
        try:
            monitor.tick(session,valid,notify)
        except StopRequested:
            print("Authenticated stop requested. Closing reminder worker.")
            root.destroy()
            return
        except (PermissionError,AlreadyRunning):
            print("Reminder authorization expired or another worker is active. Stopping.")
            root.destroy()
            return
        except Exception:
            # Keep task data and exception internals out of the console.
            label.configure(text="Reminder check unavailable. Retrying in ten seconds.")
        root.after(INTERVAL*1000,poll)

    try:
        root.after(0,poll)
        root.mainloop()
    finally:
        try:
            monitor.stop(session)
        except Exception:
            print("Could not clear heartbeat; it will expire.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Manage local JARVIS reminders")
    parser.add_argument("action", nargs="?", default="start", choices=("start","status","stop"))
    args = parser.parse_args(argv)
    os.chdir(Path(__file__).resolve().parent)
    from operator_auth import _verify_pin
    name = input("Local JARVIS operator: ")
    try:
        session,valid = authorize(name,getpass.getpass("PIN/passphrase: "),account=account,verify=_verify_pin)
    except PermissionError:
        raise SystemExit("Local operator authentication failed.") from None
    if not valid():
        raise SystemExit("Local operator authorization expired.")
    monitor = ReminderMonitor()
    if args.action == "status":
        print(json.dumps(monitor.status(session), indent=2))
    elif args.action == "stop":
        if monitor.request_stop(session):
            print("Stop requested. Check status after the next worker poll.")
        else:
            print("No active reminder worker for this operator.")
    else:
        print("Reminder worker runs for up to 12 hours. Minimize its window; close it to stop.")
        desktop(session,valid,monitor)


if __name__ == "__main__":
    main()
