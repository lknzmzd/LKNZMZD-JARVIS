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


def diagnostics(status=None):
    """Local configuration and process-local request outcomes, not a network probe."""
    if status is None:
        from assistant import assistant_status
        status = assistant_status()
    def outcome(value):
        if not isinstance(value, dict) or not value.get('outcome'):
            return 'Not tested in this process'
        code = value['outcome']
        if code == 'success':
            return 'Last request succeeded'
        if code == 'pending':
            return 'Request in progress'
        if code in ('HTTP 401', 'HTTP 403'):
            return 'Authentication or model access failed'
        if code == 'HTTP 429':
            return 'Rate limited'
        if code in ('APITimeoutError', 'TimeoutError', 'APIConnectionError', 'HTTP 502', 'HTTP 503', 'HTTP 504'):
            return 'Connection, service or timeout failure'
        return 'Last request failed'
    mode = status.get('provider_mode')
    if mode == 'offline':
        text = 'Cloud reasoning disabled by configuration'
    elif not status.get('has_openai_package'):
        text = 'Python OpenAI SDK missing'
    elif not status.get('available'):
        text = 'No eligible text provider configured'
    else:
        text = 'Text provider configured (not a live connection check)'
    if status.get('camera_vision_provider') == 'nvidia' and status.get('camera_vision_model') not in (None, 'invalid configuration'):
        vision = 'NVIDIA image analysis configured (not a live connection check)'
    else:
        vision = 'NVIDIA image analysis not configured; check setup_nvidia_vision.py'
    return {'text': text, 'vision': vision,
            'last_text': outcome(status.get('last_text_request')),
            'last_vision': outcome(status.get('last_camera_request')),
            'nvidia_key_configured': bool(status.get('has_nvidia_api_key'))}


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
