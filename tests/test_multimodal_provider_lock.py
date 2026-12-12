import os
from unittest.mock import patch, MagicMock
import pytest
import assistant


@pytest.mark.parametrize('settings', [
    {'JARVIS_AI_PROVIDER': 'openai', 'OPENAI_API_KEY': 'test-only'},
    {'JARVIS_AI_PROVIDER': 'offline'},
    {'JARVIS_AI_PROVIDER': 'nvidia', 'NVIDIA_API_KEY': 'test-only', 'JARVIS_NVIDIA_CAMERA_OPT_IN': '1', 'JARVIS_NVIDIA_CAMERA_MODEL': 'omni'},
])
def test_approved_super_model_cannot_switch_provider_or_model(settings):
    with patch.dict(os.environ, settings, clear=True), patch.object(assistant, 'OpenAI', MagicMock()) as sdk:
        with pytest.raises(RuntimeError, match='Approved NVIDIA vision'):
            assistant.ask_jarvis_about_camera('Describe', 'data:image/png;base64,abc',
                                             expected_nvidia_model=assistant.NVIDIA_CAMERA_MODELS['super'])
        sdk.assert_not_called()
