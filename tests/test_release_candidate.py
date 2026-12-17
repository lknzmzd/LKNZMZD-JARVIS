"""Release metadata and startup safety checks without starting real services."""
import json
from pathlib import Path
import subprocess
import sys

import pytest
from dashboard_startup import prepare_dashboard, StartupBlocked
from jarvis.runtime.release_info import VERSION, DISPLAY_VERSION, release_info

ROOT = Path(__file__).resolve().parents[1]


def test_release_metadata_and_cli(tmp_path):
    result = subprocess.run([sys.executable, str(ROOT/"launcher.py"), "--version"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0 and result.stdout.strip() == VERSION
    result = subprocess.run([sys.executable, str(ROOT/"launcher.py"), "release"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0 and json.loads(result.stdout) == release_info()
    assert release_info()["production_ready"] is False
    assert not list(tmp_path.iterdir())
    assert DISPLAY_VERSION in (ROOT/"README.md").read_text(encoding="utf-8")
    assert DISPLAY_VERSION in (ROOT/"CHANGELOG.md").read_text(encoding="utf-8")


def test_startup_literal_config_and_process_precedence(tmp_path):
    (tmp_path/".env").write_text("JARVIS_HARDWARE_ENABLED=1\nJARVIS_SIMULATION_MODE=1\nNVIDIA_API_KEY=synthetic-secret\n")
    env={"JARVIS_HARDWARE_ENABLED":"0"}
    assert prepare_dashboard(tmp_path,env)==tmp_path.resolve()
    assert env["JARVIS_HARDWARE_ENABLED"]=="0"
    assert env["NVIDIA_API_KEY"]=="synthetic-secret"
    assert env["JARVIS_SIMULATION_MODE"]=="1"


@pytest.mark.parametrize("name,value",[
    ("JARVIS_SIMULATION_MODE","0"),("JARVIS_HARDWARE_ENABLED","1"),
    ("JARVIS_ALLOW_DOOR_UNLOCK","yes"),("JARVIS_ALLOW_SERVO_MOTION","true"),
    ("JARVIS_CONFIRM_DANGEROUS","off"),("JARVIS_HARDWARE_ENABLED","invalid"),
    ("JARVIS_BAUD_RATE","invalid"),("JARVIS_ACTION_COOLDOWN_SECONDS","-1")])
def test_unsafe_configuration_rejected_without_mutation(tmp_path,name,value):
    (tmp_path/".env").write_text("NVIDIA_API_KEY=synthetic-secret\n")
    env={name:value}
    with pytest.raises(StartupBlocked) as exc:
        prepare_dashboard(tmp_path,env)
    assert name in str(exc.value) and "synthetic-secret" not in str(exc.value)
    assert env=={name:value}


def test_default_config_and_no_interpolation(tmp_path):
    (tmp_path/".env").write_text("JARVIS_SIMULATION_MODE=${UNDEFINED}\n")
    with pytest.raises(StartupBlocked):
        prepare_dashboard(tmp_path,{})
    (tmp_path/".env").unlink()
    assert prepare_dashboard(tmp_path,{})==tmp_path.resolve()


@pytest.mark.parametrize("args", [["--host","0.0.0.0"],["--port","80"],["--port","garbage"]])
def test_launcher_rejects_invalid_dashboard_endpoint(tmp_path,args):
    result=subprocess.run([sys.executable,str(ROOT/"launcher.py"),"dashboard",*args],
                          cwd=tmp_path,capture_output=True,text=True,timeout=30)
    assert result.returncode==2
    assert "error:" in result.stderr
    assert not list(tmp_path.iterdir())
