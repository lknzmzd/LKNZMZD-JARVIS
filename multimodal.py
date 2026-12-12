"""Explicit, single-image NVIDIA analysis; no command or memory routing."""
from threading import Lock

MAX_IMAGE_URL = 4_200_000
MAX_BODY = 4_300_000
MAX_QUESTION = 2000
_LOCK = Lock()


def configuration():
    import assistant
    if assistant.camera_vision_provider() != 'nvidia':
        return None
    try:
        return {'provider': 'nvidia', 'model': assistant.camera_model()}
    except RuntimeError:
        return None


def analyze_image(body, *, authenticated, config=configuration, analyze=None):
    """No capture, retries, history, automatic context or tool dispatch."""
    def fail(message, status):
        return {'error': message}, status
    if not authenticated:
        return fail('Sign in before using image analysis.', 401)
    if not isinstance(body, dict):
        return fail('Expected a JSON object.', 400)
    if set(body) != {'question', 'image', 'provider', 'model', 'consent'}:
        return fail('Unexpected or missing image request fields.', 400)
    if body['consent'] is not True:
        return fail('Approve this image and question upload first.', 403)
    question, image = body['question'], body['image']
    if not isinstance(question, str) or not question.strip() or len(question) > MAX_QUESTION:
        return fail('Enter a question of 1–2000 characters.', 400)
    if not isinstance(image, str) or len(image) > MAX_IMAGE_URL or not image.startswith(('data:image/jpeg;base64,', 'data:image/png;base64,')):
        return fail('Choose a JPEG or PNG image within the size limit.', 400)
    selected = config()
    if not selected:
        return fail('NVIDIA vision unavailable. Check local NVIDIA setup and restart.', 503)
    if body['provider'] != selected['provider'] or body['model'] != selected['model']:
        return fail('Vision configuration changed. Refresh and approve again.', 409)
    if not _LOCK.acquire(blocking=False):
        return fail('Another image analysis is running. No upload attempted.', 409)
    try:
        if analyze is None:
            from assistant import ask_jarvis_about_camera
            analyze = ask_jarvis_about_camera
        answer = analyze(question.strip(), image, expected_nvidia_model=selected['model'])
        if not isinstance(answer, str) or not answer.strip():
            return fail('Vision returned no complete answer.', 502)
        return {'answer': answer[:32000], 'provider': selected['provider'], 'model': selected['model'],
                'stored': False, 'executed': False}, 200
    except Exception:
        return fail('Image analysis failed. No automatic retry or fallback. Check NVIDIA vision setup and image format.', 502)
    finally:
        _LOCK.release()
