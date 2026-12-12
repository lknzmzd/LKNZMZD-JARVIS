from unittest.mock import Mock
import pytest
from multimodal import analyze_image, diagnostics, _LOCK, MAX_IMAGE_URL

CONFIG = {'provider': 'nvidia', 'model': 'synthetic-model'}
BODY = dict(CONFIG, question='Describe this image.', image='data:image/png;base64,YQ==', consent=True)


@pytest.mark.parametrize('changes,authenticated,expected', [
    ({}, False, 401), ({'consent': False}, True, 403),
    ({'consent': 1}, True, 403), ({'question': ' '}, True, 400),
    ({'question': 'x' * 2001}, True, 400), ({'question': None}, True, 400),
    ({'image': 'https://example.invalid/a.png'}, True, 400),
    ({'image': 'data:image/svg+xml;base64,YQ=='}, True, 400),
    ({'image': 'data:image/png;base64,' + 'a' * MAX_IMAGE_URL}, True, 400),
    ({'provider': 'openai'}, True, 409), ({'model': 'changed'}, True, 409),
    ({'extra': 'not permitted'}, True, 400),
])
def test_rejections_before_provider_call(changes, authenticated, expected):
    invoke = Mock()
    result, status = analyze_image(dict(BODY, **changes), authenticated=authenticated,
                                   config=lambda: CONFIG, analyze=invoke)
    assert status == expected and 'error' in result
    invoke.assert_not_called()


def test_approved_request_exactly_once_and_no_context():
    invoke = Mock(return_value='Visible detail')
    result, status = analyze_image(BODY, authenticated=True, config=lambda: CONFIG, analyze=invoke)
    assert status == 200 and result == dict(CONFIG, answer='Visible detail', stored=False, executed=False)
    invoke.assert_called_once_with(BODY['question'], BODY['image'], expected_nvidia_model=CONFIG['model'])


def test_unconfigured_and_concurrent_requests():
    invoke = Mock()
    assert analyze_image(BODY, authenticated=True, config=lambda: None, analyze=invoke)[1] == 503
    with _LOCK:
        assert analyze_image(BODY, authenticated=True, config=lambda: CONFIG, analyze=invoke)[1] == 409
    invoke.assert_not_called()


def test_failure_redacted_no_retry_and_lock_released():
    invoke = Mock(side_effect=RuntimeError('sensitive provider detail'))
    result, status = analyze_image(BODY, authenticated=True, config=lambda: CONFIG, analyze=invoke)
    assert status == 502 and 'sensitive' not in result['error']
    assert invoke.call_count == 1
    assert analyze_image(BODY, authenticated=True, config=lambda: CONFIG, analyze=lambda *a, **k: 'ok')[1] == 200


@pytest.mark.parametrize('answer', ['', '  ', None])
def test_empty_answer_rejected(answer):
    assert analyze_image(BODY, authenticated=True, config=lambda: CONFIG, analyze=lambda *a, **k: answer)[1] == 502


def test_diagnostics_redacted_and_configuration_not_connectivity():
    data = diagnostics({'available': True, 'has_openai_package': True, 'has_nvidia_api_key': True,
                        'camera_vision_provider': 'nvidia', 'camera_vision_model': 'some-model',
                        'last_text_request': {'outcome': 'HTTP 401', 'secret': 'private'},
                        'last_camera_request': {'outcome': 'unexpected secret detail'}})
    assert 'not a live connection check' in data['text'] and 'not a live connection check' in data['vision']
    assert data['last_text'] == 'Authentication or model access failed'
    assert data['last_vision'] == 'Last request failed'
    assert 'secret' not in str(data) and 'private' not in str(data)
    assert diagnostics({'provider_mode': 'offline'})['text'] == 'Cloud reasoning disabled by configuration'
    assert diagnostics({})['last_vision'] == 'Not tested in this process'
