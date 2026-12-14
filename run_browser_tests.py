"""Discover and execute all committed browser-controller suites; no browser/device required."""
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parent
    node = shutil.which("node")
    suites = sorted((root / "tests").glob("test_*.cjs"))
    if not node or not suites:
        print("Node.js or browser-controller tests missing.", file=sys.stderr)
        return 1
    failed = []
    for suite in suites:
        print(f"=== {suite.name} ===", flush=True)
        try:
            result = subprocess.run([node, str(suite)], cwd=root, timeout=60, check=False)
            if result.returncode:
                failed.append(suite.name)
        except (OSError, subprocess.TimeoutExpired):
            failed.append(suite.name)
    print(f"Browser suites: {len(suites)-len(failed)}/{len(suites)} passed.", flush=True)
    if failed:
        print("Failed: " + ", ".join(failed), file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
