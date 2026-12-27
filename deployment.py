"""V10.47 local deployment checks and bounded personal SQLite recovery.

No service starts, provider calls, device access or live database replacement.
"""
import argparse
from contextlib import closing
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parent
DATABASES = (
    "personal_tasks.sqlite3", "personal_plans.sqlite3",
    "personal_intelligence.sqlite3", "document_library.sqlite3",
    "workspace_profiles.sqlite3", "bench_log.sqlite3",
)
MAX_BYTES = 512 * 1024 * 1024
MAX_TOTAL = 1024 * 1024 * 1024
MANIFEST = "manifest.json"
TRUE = {"1", "true", "yes", "on"}
FALSE = {"0", "false", "no", "off"}
SAFE = {"JARVIS_SIMULATION_MODE": True, "JARVIS_HARDWARE_ENABLED": False,
        "JARVIS_ALLOW_DOOR_UNLOCK": False, "JARVIS_ALLOW_SERVO_MOTION": False,
        "JARVIS_CONFIRM_DANGEROUS": True}
REQUIRED = ("Flask", "python-dotenv", "httpx", "cryptography", "waitress",
            "openai", "pydantic", "pillow", "numpy", "psutil", "pypdf",
            "python-docx", "flask-sock", "simple-websocket")


def preflight(root=ROOT, environ=None):
    """Report only fixed check names, not values, secrets or local paths."""
    root = Path(root)
    env = {}
    checks = []

    def add(name, passed, detail):
        checks.append(dict(check=name, passed=bool(passed), detail=detail))

    try:
        from dotenv import dotenv_values
        config = root / ".env"
        if config.is_file():
            env.update(dotenv_values(config, interpolate=False))
        add("configuration", True, "Read local configuration without exporting values.")
    except (ImportError, OSError, UnicodeError, ValueError):
        add("configuration", False, "Configuration unavailable or unreadable.")
    env.update(os.environ if environ is None else environ)
    add("python", sys.version_info[:2] == (3,12), "Python 3.12 is the validated deployment baseline.")
    for name in REQUIRED:
        try:
            importlib.metadata.version(name)
            present = True
        except importlib.metadata.PackageNotFoundError:
            present = False
        add("dependency:"+name,present,"Installed distribution required; run pip check separately.")
    for name, expected in SAFE.items():
        raw = env.get(name, "1" if expected else "0")
        value = raw.strip().lower() if isinstance(raw,str) else ""
        add("safety:"+name,value in (TRUE if expected else FALSE),"Required conservative setting.")
    for name, default, low, high in (
        ("JARVIS_BAUD_RATE","115200",1,10000000),
        ("JARVIS_ACTION_COOLDOWN_SECONDS","2",0,3600)):
        raw=env.get(name,default)
        valid=isinstance(raw,str) and bool(re.fullmatch(r"[0-9]{1,8}",raw)) and low<=int(raw)<=high
        add("numeric:"+name,valid,"Expected bounded integer.")
    provider=env.get("JARVIS_AI_PROVIDER","auto")
    add("provider",provider in ("auto","nvidia","openai","offline"),"Recognized provider selection; no connection tested.")
    add("assets",all((root/p).is_file() for p in ("dashboard.py","templates/dashboard.html","static/dashboard.js","static/workspace_shell.css")),"Required local dashboard assets.")
    try:
        free=shutil.disk_usage(root).free
        add("disk",free>=1024**3,"At least 1 GiB project-volume free space.")
    except OSError:
        add("disk",False,"Unable to inspect project volume.")
    return dict(ok=all(c["passed"] for c in checks),checks=checks,
                note="Readiness checks only. No live service or security certification.")


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular local file.")
    # Windows junction/reparse points are not accepted as source files.
    if getattr(path.lstat(),"st_file_attributes",0)&0x400:
        raise ValueError("Reparse points are not supported.")
    size=path.stat().st_size
    if not 0<size<=MAX_BYTES:
        raise ValueError("File outside supported size limit.")
    return size


def external(path, root):
    path=Path(path).resolve()
    root=Path(root).resolve()
    if path==root or path.is_relative_to(root):
        raise ValueError("Choose a private directory outside the repository.")
    return path


def digest(path):
    regular(path)
    hasher=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def inspect_db(path):
    regular(path)
    # Snapshot files are closed, standalone databases. Do not ignore a WAL.
    if any(path.with_name(path.name+s).exists() for s in ("-wal","-shm","-journal")):
        raise ValueError("Unexpected database sidecar in backup.")
    end=time.monotonic()+30
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)) as conn:
        conn.set_progress_handler(lambda:int(time.monotonic()>end),10000)
        if conn.execute("PRAGMA quick_check").fetchall()!=[("ok",)]:
            raise ValueError("Database integrity check failed.")


def snapshot(source,target):
    regular(source)
    end=time.monotonic()+60
    def progress(status,remaining,total):
        if time.monotonic()>end or total*65536>MAX_BYTES*16:
            raise ValueError("Snapshot exceeded work budget.")
    with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True,timeout=3)) as src:
        pages=src.execute("PRAGMA page_count").fetchone()[0]
        page_size=src.execute("PRAGMA page_size").fetchone()[0]
        if pages*page_size>MAX_BYTES:
            raise ValueError("Database exceeds snapshot limit.")
        with closing(sqlite3.connect(target)) as dst:
            src.backup(dst,pages=128,progress=progress,sleep=.1)
            dst.execute("PRAGMA journal_mode=DELETE")
    inspect_db(target)


def verify(directory,root=ROOT):
    directory=external(directory,root)
    manifest=directory/MANIFEST
    if regular(manifest)>16384:
        raise ValueError("Manifest exceeds limit.")
    with manifest.open("rb") as stream:
        data=json.load(stream)
    if not isinstance(data,dict) or set(data)!={"format","files"} or type(data["format"]) is not int or data["format"]!=1:
        raise ValueError("Unsupported backup manifest.")
    files=data["files"]
    if not isinstance(files,dict) or not files or not set(files)<=set(DATABASES):
        raise ValueError("Invalid backup file list.")
    if {p.name for p in directory.iterdir()}!=set(files)|{MANIFEST}:
        raise ValueError("Unexpected or missing backup files.")
    total=0
    for name,entry in files.items():
        if not isinstance(entry,dict) or set(entry)!={"bytes","sha256"} or type(entry["bytes"]) is not int or not isinstance(entry["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",entry["sha256"]):
            raise ValueError("Invalid manifest entry.")
        path=directory/name
        size=regular(path)
        total+=size
        if total>MAX_TOTAL or size!=entry["bytes"] or digest(path)!=entry["sha256"]:
            raise ValueError("Backup size or digest mismatch.")
        inspect_db(path)
    return data


def create_backup(root,destination):
    root=Path(root).resolve()
    destination=external(destination,root)
    data=root/"data"
    if data.is_symlink() or data.resolve()!=data or getattr(data.lstat(),"st_file_attributes",0)&0x400:
        raise ValueError("Linked data directory is not supported.")
    sources=[data/name for name in DATABASES if (data/name).exists() or (data/name).is_symlink()]
    if not sources:
        raise ValueError("No supported personal databases found.")
    if sum(regular(p) for p in sources)>MAX_TOTAL:
        raise ValueError("Backup exceeds total size limit.")
    destination.mkdir(mode=0o700,parents=False,exist_ok=False)
    files={}
    total=0
    for source in sources:
        target=destination/source.name
        snapshot(source,target)
        if os.name!="nt":
            target.chmod(0o600)
        size=regular(target)
        total+=size
        if total>MAX_TOTAL:
            raise ValueError("Backup exceeds total size limit.")
        files[source.name]={"bytes":size,"sha256":digest(target)}
    with (destination/MANIFEST).open("x",encoding="utf-8") as stream:
        json.dump({"format":1,"files":files},stream,indent=2,sort_keys=True)
    if os.name!="nt":
        (destination/MANIFEST).chmod(0o600)
    return verify(destination,root)


def stage_recovery(root,source,destination):
    source=external(source,root)
    destination=external(destination,root)
    if destination==source or destination.is_relative_to(source):
        raise ValueError("Recovery must use a separate new directory.")
    data=verify(source,root)
    destination.mkdir(mode=0o700,parents=False,exist_ok=False)
    for name in data["files"]:
        with (source/name).open("rb") as src,(destination/name).open("xb") as dst:
            shutil.copyfileobj(src,dst,length=1024*1024)
        if os.name!="nt":
            (destination/name).chmod(0o600)
    with (destination/MANIFEST).open("x",encoding="utf-8") as stream:
        json.dump(data,stream,indent=2,sort_keys=True)
    if os.name!="nt":
        (destination/MANIFEST).chmod(0o600)
    return verify(destination,root)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("check")
    sub.add_parser("backup").add_argument("destination",type=Path)
    sub.add_parser("verify").add_argument("source",type=Path)
    recover=sub.add_parser("stage")
    recover.add_argument("source",type=Path)
    recover.add_argument("destination",type=Path)
    args=parser.parse_args()
    try:
        if args.action=="check":
            report=preflight()
            print(json.dumps(report,indent=2))
            return int(not report["ok"])
        if args.action=="backup":
            print("Stop all JARVIS processes first. Snapshots contain private unencrypted data. Use a private, encrypted disk outside Git.")
            if input("Type BACKUP to confirm services are stopped: ")!="BACKUP":
                return 1
            result=create_backup(ROOT,args.destination)
        elif args.action=="verify":
            result=verify(args.source)
        else:
            print("Stage only: no live data will be replaced. Use a new private directory.")
            if input("Type STAGE to confirm: ")!="STAGE":
                return 1
            result=stage_recovery(ROOT,args.source,args.destination)
        print(json.dumps({"ok":True,"databases":sorted(result["files"])},indent=2))
        return 0
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,KeyboardInterrupt,EOFError):
        print("Operation failed or cancelled. No live database replacement performed. Any partial output is unverified; review or delete it manually.",file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
