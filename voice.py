from __future__ import annotations

from typing import Optional

try:
    import pyttsx3
except Exception:
    pyttsx3 = None

try:
    import speech_recognition as sr
except Exception:
    sr = None

_engine: Optional[object] = None
_engine_error: Optional[str] = None
_recognizer: Optional[object] = sr.Recognizer() if sr is not None else None


def _get_engine() -> Optional[object]:
    global _engine, _engine_error

    if _engine is not None:
        return _engine

    if pyttsx3 is None:
        _engine_error = "pyttsx3 is not installed"
        return None

    try:
        _engine = pyttsx3.init()
        _engine_error = None
        return _engine
    except Exception as exc:
        _engine = None
        _engine_error = str(exc)
        return None


def voice_status() -> dict:
    engine = _get_engine()
    return {
        "tts_available": engine is not None,
        "stt_available": sr is not None,
        "engine_error": _engine_error,
    }


def speak(text: str):
    if not text:
        return

    engine = _get_engine()
    if engine is None:
        print(f"[JARVIS:TTS unavailable] {text}")
        return

    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as exc:
        print(f"[JARVIS:TTS error] {exc}")
        print(text)


def listen(timeout: int = 5, phrase_time_limit: int = 8) -> str:
    if sr is None or _recognizer is None:
        return ""

    try:
        with sr.Microphone() as source:
            print("Listening...")
            _recognizer.adjust_for_ambient_noise(source, duration=0.8)
            try:
                audio = _recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit,
                )
            except sr.WaitTimeoutError:
                return ""
    except Exception as exc:
        print(f"Speech input unavailable: {exc}")
        return ""

    try:
        text = _recognizer.recognize_google(audio)
        print("You:", text)
        return text
    except sr.UnknownValueError:
        return ""
    except sr.RequestError as exc:
        print("Speech recognition error:", exc)
        return ""
    except Exception as exc:
        print(f"Speech recognition failed: {exc}")
        return ""
