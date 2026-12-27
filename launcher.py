from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from jarvis.runtime.release_info import VERSION, release_info

from runtime_health import collect_runtime_health, summarize_runtime_health


def main():
    parser = argparse.ArgumentParser(description="Jarvis launcher")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("mode", nargs="?", default="health", choices=["release", "health", "doctor", "text", "voice", "dashboard", "monitor", "jobs", "approvals", "skills", "brain", "reminders", "reminder-status", "reminder-stop"])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default="5000")
    parser.add_argument("--open-browser", action="store_true", help="Open the local dashboard after binding")
    parser.add_argument("--bench-usb", action="store_true", help="Offer browser USB access for the C3M1 RGB bench only")
    args = parser.parse_args()
    if args.mode == "release":
        print(json.dumps(release_info(), indent=2))
        return
    # Relative legacy data paths and child scripts must share the same root.
    os.chdir(Path(__file__).resolve().parent)

    if args.mode in {"reminders", "reminder-status", "reminder-stop"}:
        action = {"reminders": "start", "reminder-status": "status", "reminder-stop": "stop"}[args.mode]
        raise SystemExit(subprocess.call([sys.executable, "reminder_worker.py", action]))

    if args.mode == "health":
        health = collect_runtime_health()
        summary = summarize_runtime_health(health)
        print(json.dumps({"summary": summary, "details": health}, indent=2))
        return

    if args.mode == "doctor":
        subprocess.run([sys.executable, "jarvis_doctor.py"], check=False)
        return

    if args.mode == "skills":
        from skill_registry import registry_summary
        print(json.dumps(registry_summary(), indent=2))
        return

    if args.mode == "brain":
        from jarvis.intelligence.agent_brain import brain_status
        print(json.dumps(brain_status(), indent=2))
        return

    if args.mode in {"dashboard", "monitor"}:
        if args.host not in ("127.0.0.1", "localhost"):
            parser.error("Dashboard is localhost-only.")
        if not args.port.isascii() or not args.port.isdecimal() or len(args.port)>5 or not 1024 <= int(args.port) <= 65535:
            parser.error("Choose a local dashboard port from 1024 to 65535.")
        command = [sys.executable, "dashboard.py", "--host", "127.0.0.1", "--port", str(args.port)]
        if args.bench_usb:
            command.append("--bench-usb")
        if args.open_browser:
            command.append("--open-browser")
        raise SystemExit(subprocess.call(command))

    if args.mode == "jobs":
        from job_queue import job_summary
        print(json.dumps(job_summary(), indent=2))
        return

    if args.mode == "approvals":
        from approval_manager import approval_summary
        print(json.dumps(approval_summary(), indent=2))
        return

    if args.mode == "text":
        subprocess.run([sys.executable, "main.py", "--text"], check=False)
        return

    subprocess.run([sys.executable, "main.py"], check=False)


if __name__ == "__main__":
    main()
