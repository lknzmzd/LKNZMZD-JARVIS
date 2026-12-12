"""Opt-in, one-shot dashboard dictation; never executes a transcript."""
from threading import Lock

LANGUAGES = frozenset({'en-US', 'de-DE', 'tr-TR', 'az-AZ', 'ru-RU', 'zh-CN'})
_CAPTURE_LOCK = Lock()


def _bounded(value, default, minimum, maximum):
    try:
        return min(maximum, max(minimum, int(value)))
    except (ValueError, TypeError, OverflowError):
        return default


def _recognize(language, timeout, phrase_time_limit):
    import speech_recognition as sr
    recognizer = sr.Recognizer()
    recognizer.operation_timeout = 15
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        except sr.WaitTimeoutError:
            return ''
    try:
        return recognizer.recognize_google(audio, language=language)
    except sr.UnknownValueError:
        return ''


def dictate(body, *, authenticated, capture=None):
    """Return a response payload and HTTP status. No routing, TTS or logging."""
    if not authenticated:
        return {'error': 'Sign in before using dashboard dictation.'}, 401
    if body.get('cloud_audio_consent') is not True:
        return {'error': 'Explicit consent to cloud speech recognition is required.'}, 403
    language = body.get('language', 'en-US')
    if not isinstance(language, str) or language not in LANGUAGES:
        return {'error': 'Unsupported dictation language.'}, 400
    timeout = _bounded(body.get('timeout'), 7, 1, 10)
    phrase = _bounded(body.get('phrase_time_limit'), 12, 1, 15)
    if not _CAPTURE_LOCK.acquire(blocking=False):
        return {'error': 'Microphone capture is already in progress.'}, 409
    try:
        heard = str((capture or _recognize)(language, timeout, phrase) or '').strip()[:4000]
        return {'heard': heard, 'route': 'voice_dictation', 'executed': False}, 200
    except (ImportError, OSError):
        return {'error': 'Microphone or speech recognition dependency unavailable.'}, 503
    except Exception:
        return {'error': 'Speech recognition failed. No command was executed.'}, 502
    finally:
        _CAPTURE_LOCK.release()
