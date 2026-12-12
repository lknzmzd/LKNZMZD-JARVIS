from __future__ import annotations

import subprocess
import sys


def run(cmd: list[str]) -> int:
    print('+', ' '.join(cmd))
    return subprocess.call(cmd)


def main() -> int:
    code = run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
    if code != 0:
        return code
    print('\nCore install complete. Optional voice/vision/hardware packages are in requirements-optional.txt.')
    print('Next: copy .env.example to .env, set OPENAI_API_KEY if you want cloud brain mode, then run:')
    print('  python launcher.py health')
    print('  python launcher.py dashboard --host 127.0.0.1 --port 5000')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
