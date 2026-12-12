"""Synthetic image diagnostics only; never accesses the webcam."""
import argparse
import base64
import os
import re
from io import BytesIO
from pathlib import Path
from time import monotonic
from dotenv import set_key
from PIL import Image, ImageDraw
from assistant import ask_jarvis_about_camera, camera_vision_provider, camera_model, camera_timeout, assistant_status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', choices=['omni', 'super'], help='Test one model for this process only')
    parser.add_argument('--activate', action='store_true', help='Save the selected model only after a successful test')
    args = parser.parse_args()
    if args.activate and not args.model:
        parser.error('--activate requires --model')
    if args.model:
        os.environ['JARVIS_NVIDIA_CAMERA_MODEL'] = args.model
    if camera_vision_provider() != 'nvidia':
        raise SystemExit('NVIDIA camera provider not enabled. Run python setup_nvidia_vision.py first.')
    image = Image.new('RGB', (384, 384), 'white')
    ImageDraw.Draw(image).rectangle((92, 92, 291, 291), fill='red')
    buffer = BytesIO()
    image.save(buffer, 'JPEG', quality=82)
    url = 'data:image/jpeg;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii')
    print(f'Model: {camera_model()} | Read timeout: {camera_timeout():g}s | Streaming: yes', flush=True)
    print('Sending synthetic red square only. No webcam image will be sent.', flush=True)
    start = monotonic()
    try:
        answer = ask_jarvis_about_camera('What color and shape is centered in this image? Answer in one short sentence.', url)
    except RuntimeError as exc:
        print(f'FAILED: {exc}')
        print('Camera request status:', assistant_status()['last_camera_request'])
        print('No automatic retries, no camera upload, no settings changed.')
        return 1
    print(answer)
    print(f'Elapsed: {monotonic()-start:.1f}s')
    if not re.search(r'\bred\b', answer, re.I) or not re.search(r'\bsquare\b', answer, re.I):
        print('Unexpected answer. Model not activated.')
        return 2
    print('Synthetic image smoke test passed; no webcam image sent.')
    if args.activate:
        path = Path(__file__).resolve().with_name('.env')
        set_key(str(path), 'JARVIS_NVIDIA_CAMERA_MODEL', args.model)
        print('Camera model saved. Restart JARVIS.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
