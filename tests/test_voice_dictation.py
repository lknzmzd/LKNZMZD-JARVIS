from unittest.mock import Mock
import pytest
import voice_dictation as voice


@pytest.mark.parametrize('auth,consent,status', [(False, True, 401), (True, False, 403), (True, 'true', 403), (True, 1, 403)])
def test_consent_and_auth_before_capture(auth, consent, status):
    capture = Mock()
    assert voice.dictate({'cloud_audio_consent': consent}, authenticated=auth, capture=capture)[1] == status
    capture.assert_not_called()


def test_transcript_only_and_bounds():
    capture = Mock(return_value='unlock door')
    payload, status = voice.dictate({'cloud_audio_consent': True, 'language': 'de-DE', 'timeout': 999, 'phrase_time_limit': -1}, authenticated=True, capture=capture)
    assert status == 200 and payload == {'heard': 'unlock door', 'route': 'voice_dictation', 'executed': False}
    capture.assert_called_once_with('de-DE', 10, 1)


@pytest.mark.parametrize('language', ['invalid', [], None])
def test_language_validation(language):
    capture = Mock()
    assert voice.dictate({'cloud_audio_consent': True, 'language': language}, authenticated=True, capture=capture)[1] == 400
    capture.assert_not_called()


def test_capture_failure_releases_lock_and_hides_detail():
    body = {'cloud_audio_consent': True}
    payload, status = voice.dictate(body, authenticated=True, capture=Mock(side_effect=RuntimeError('private detail')))
    assert status == 502 and 'private detail' not in str(payload)
    assert voice.dictate(body, authenticated=True, capture=Mock(return_value='hello'))[1] == 200


def test_concurrent_capture_rejected():
    capture = Mock()
    with voice._CAPTURE_LOCK:
        assert voice.dictate({'cloud_audio_consent': True}, authenticated=True, capture=capture)[1] == 409
    capture.assert_not_called()


def test_empty_and_bounded_transcript():
    body = {'cloud_audio_consent': True}
    assert voice.dictate(body, authenticated=True, capture=Mock(return_value=' '))[0]['heard'] == ''
    assert len(voice.dictate(body, authenticated=True, capture=Mock(return_value='x'*5000))[0]['heard']) == 4000


def test_missing_dependency():
    assert voice.dictate({'cloud_audio_consent': True}, authenticated=True, capture=Mock(side_effect=ImportError))[1] == 503
