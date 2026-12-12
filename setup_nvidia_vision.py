"""Opt in/out of NVIDIA cloud processing for explicit camera questions."""
from pathlib import Path
from dotenv import set_key
from assistant import provider_available
import sys

if __name__ == '__main__':
    path = Path(__file__).resolve().with_name('.env')
    if sys.argv[1:] == ['--disable']:
        path.touch(exist_ok=True)
        set_key(str(path), 'JARVIS_NVIDIA_CAMERA_OPT_IN', '0')
        print('NVIDIA camera analysis disabled. Restart JARVIS.')
    elif sys.argv[1:]:
        raise SystemExit('Usage: python setup_nvidia_vision.py [--disable]')
    else:
        if not provider_available('nvidia'):
            raise SystemExit('NVIDIA is not configured. Run python setup_nvidia.py first.')
        print('Explicit camera questions will send one webcam image and the question to NVIDIA cloud. Do not capture other people or confidential material without permission. Existing screen, door and monitoring routines are unchanged.')
        if input('Enable NVIDIA camera analysis? Type YES: ').strip() != 'YES':
            raise SystemExit('No settings changed.')
        path.touch(exist_ok=True)
        set_key(str(path), 'JARVIS_NVIDIA_CAMERA_OPT_IN', '1')
        print('Enabled. Restart JARVIS.')
