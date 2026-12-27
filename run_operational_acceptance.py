"""Disposable, loopback-only process acceptance. Never use operational data."""
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import httpx

ROOT=Path(__file__).resolve().parent
PASSWORD="Synthetic-acceptance-passphrase-42"


def main():
    with tempfile.TemporaryDirectory(prefix="jarvis-acceptance-") as tmp:
        root=Path(tmp)/"source"
        root.mkdir()
        # Copy source files only. No .env, data, logs, captures, Git or local models.
        for path in ROOT.glob("*.py"):
            if path.is_file() and not path.is_symlink():
                shutil.copy2(path,root/path.name)
        # Package modules are source, not runtime data; copy only Python files.
        for path in (ROOT/"jarvis").rglob("*.py"):
            if not path.is_file() or path.is_symlink() or "__pycache__" in path.parts:
                continue
            out=root/path.relative_to(ROOT)
            out.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(path,out)
        for folder in ("skills","static","templates"):
            src=ROOT/folder
            for path in src.rglob("*"):
                rel=path.relative_to(ROOT)
                if (not path.is_file() or path.is_symlink() or
                    any(p.startswith(".") or p in ("vendor","__pycache__") for p in rel.parts) or
                    path.suffix.lower() not in (".py",".js",".css",".html",".json",".svg",".png",".jpg",".woff2")):
                    continue
                out=root/rel
                out.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(path,out)
        env={k:v for k,v in os.environ.items() if not k.startswith(("JARVIS_","OPENAI_","NVIDIA_","SPOTIFY_","OLLAMA_"))}
        env.update(JARVIS_AI_PROVIDER="offline",OPENAI_API_KEY="",NVIDIA_API_KEY="",
                   JARVIS_SIMULATION_MODE="1",JARVIS_HARDWARE_ENABLED="0",
                   JARVIS_CAMERA_ENABLED="0",JARVIS_VOICE_ENABLED="0")
        env.pop("PYTHONPATH",None)
        setup="""import operator_auth as a
from identity_manager import add_identity
for name,role in [('accept-owner','owner'),('accept-guest','guest')]:
    add_identity(name,role)
data=a.load_operator_auth()
for name in ('accept-owner','accept-guest'):
    data['operators'][name]['pin_hash']=a._secure_pin_hash('Synthetic-acceptance-passphrase-42')
a.save_operator_auth(data)
"""
        subprocess.run([sys.executable,"-c",setup],cwd=root,env=env,check=True,timeout=30)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        # Ephemeral port selection has a small bind race; failure is not silently retried.
        with (Path(tmp)/"server.log").open("w+",encoding="utf-8") as log:
            command=[sys.executable,str(root/"dashboard.py"),"--port",str(port)]
            if "--browser" in sys.argv:
                command.append("--bench-usb")  # Disposable dashboard with mocked Web Serial.
            proc=subprocess.Popen(command,
                                  cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
            try:
                with httpx.Client(base_url=f"http://127.0.0.1:{port}",timeout=10,trust_env=False,follow_redirects=False) as client:
                    end=time.monotonic()+120
                    while True:
                        if proc.poll() is not None or time.monotonic()>end:
                            log.seek(0)
                            print(log.read()[-2000:])
                            raise RuntimeError("Disposable dashboard failed to start.")
                        try:
                            shell=client.get("/")
                            if shell.status_code==200:
                                break
                        except httpx.TransportError:
                            pass
                        time.sleep(.25)
                    from jarvis.runtime.release_info import DISPLAY_VERSION, VERSION
                    assert DISPLAY_VERSION in shell.text
                    assert client.get("/api/release").status_code==401
                    assert client.get("/static/dashboard.js").status_code==200
                    assert client.get("/",headers={"Host":"untrusted.invalid"}).status_code==403
                    def login(name):
                        res=client.post("/api/auth/login",json={"name":name,"pin":PASSWORD})
                        assert res.status_code==200,res.status_code
                        return {"X-Operator-Token":res.json()["session"]["token"]}
                    owner,guest=login("accept-owner"),login("accept-guest")
                    assert client.get("/api/release",headers=owner).json()["release"]["version"]==VERSION
                    assert client.get("/api/jobs",headers=guest).status_code==403
                    assert client.post("/api/jobs/enqueue",headers=owner,json={}).status_code==503
                    task=client.post("/api/personal/tasks",headers=owner,json={
                        "title":"Synthetic acceptance task","due":int(time.time())+600,
                        "priority":"normal","recurrence":"once"})
                    assert task.status_code==200,task.status_code
                    assert client.get("/api/personal/tasks",headers=guest).json()["tasks"]==[]
                    assert client.post("/api/auth/logout",headers=owner).status_code==200
                    assert client.get("/api/personal/tasks",headers=owner).status_code==401
                    assert (root/"data"/"personal_tasks.sqlite3").is_file()
                    assert not (Path(tmp)/"data").exists()
                    if "--browser" in sys.argv:
                        from verification.command_center import check_browser
                        check_browser(f"http://127.0.0.1:{port}", PASSWORD, os.getenv("ACCEPTANCE_SCREENSHOTS"))
                    print("Disposable CLI dashboard HTTP acceptance passed.",flush=True)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=10)


if __name__=="__main__":
    main()
