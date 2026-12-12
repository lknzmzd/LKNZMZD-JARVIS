"""Install the optional, pinned MediaPipe Hands browser assets locally.

Run from any directory with Python and Node.js/npm installed. No npm lifecycle
scripts are executed. This downloads assets, not camera data.
"""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile

VERSION = "0.4.1675469240"
ROOT = Path(__file__).resolve().parent
DEST = ROOT / "static" / "vendor" / "mediapipe-hands"


def main():
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        raise SystemExit("Install Node.js with npm, then run this script again.")
    if DEST.exists():
        if (DEST / "hands.js").is_file() and (DEST / "package.json").is_file():
            try:
                if json.loads((DEST / "package.json").read_text(encoding="utf-8")).get("version") == VERSION:
                    print("Pinned hand tracking assets already installed.")
                    return
            except (OSError, ValueError):
                pass
        raise SystemExit("Existing asset folder is incomplete or a different version. Rename it before reinstalling: " + str(DEST))
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="jarvis-hands-", dir=DEST.parent) as tmp:
        prefix = Path(tmp)
        subprocess.run(
            [npm, "install", "--prefix", str(prefix), "--ignore-scripts", "--no-audit",
             "--no-fund", "--no-package-lock", "--no-save", "--registry",
             "https://registry.npmjs.org", "@mediapipe/hands@" + VERSION],
            check=True,
        )
        source = prefix / "node_modules" / "@mediapipe" / "hands"
        metadata = json.loads((source / "package.json").read_text(encoding="utf-8"))
        if metadata.get("name") != "@mediapipe/hands" or metadata.get("version") != VERSION or not (source / "hands.js").is_file():
            raise SystemExit("Unexpected package contents; nothing installed.")
        staging = prefix / "assets"
        shutil.copytree(source, staging)
        staging.rename(DEST)
    print("Hand tracking assets installed. Refresh JARVIS; start camera only when needed.")


if __name__ == "__main__":
    main()
