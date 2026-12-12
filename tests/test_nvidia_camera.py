import os
import base64
import unittest
from io import BytesIO
from unittest.mock import patch, MagicMock
from types import SimpleNamespace as NS
from PIL import Image
import assistant

class CameraTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {'NVIDIA_API_KEY':'fake-nvidia','JARVIS_AI_PROVIDER':'nvidia'}, clear=True)
        env.start(); self.addCleanup(env.stop)
        sdk = patch.object(assistant, 'OpenAI', MagicMock())
        sdk.start(); self.addCleanup(sdk.stop)
        self.client = assistant.OpenAI.return_value.__enter__.return_value
        self.stream = self.client.chat.completions.create.return_value
        self.stream.__enter__.return_value = self.stream
        self.chunks([NS(choices=[]), self.chunk(None, None, 'hidden'), self.chunk('Red ', None), self.chunk('square','stop')])
        buf=BytesIO(); Image.new('RGB',(1600,800),'red').save(buf,'PNG')
        self.url = 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode('ascii')
    def chunk(self, content, finish, reasoning=None):
        return NS(choices=[NS(finish_reason=finish,delta=NS(content=content,reasoning_content=reasoning))])
    def chunks(self, chunks):
        self.stream.__iter__.return_value=iter(chunks)
    def enable(self):
        os.environ['JARVIS_NVIDIA_CAMERA_OPT_IN']='1'
    def test_requires_opt_in(self):
        with self.assertRaises(RuntimeError): assistant.ask_jarvis_about_camera('describe',self.url)
        assistant.OpenAI.assert_not_called()
    def test_payload_and_status(self):
        self.enable()
        answer=assistant.ask_jarvis_about_camera('describe',self.url)
        self.assertIn('Red square',answer); self.assertNotIn('hidden',answer)
        req=self.client.chat.completions.create.call_args.kwargs
        self.assertEqual(req['model'],assistant.NVIDIA_CAMERA_MODEL)
        url=req['messages'][0]['content'][1]['image_url']['url']
        self.assertTrue(url.startswith('data:image/jpeg;base64,'))
        with Image.open(BytesIO(base64.b64decode(url.split(',',1)[1]))) as im:
            self.assertEqual(im.size,(768,384))
        self.assertTrue(req['stream']); self.assertEqual(req['max_tokens'],4096)
        self.assertEqual(assistant.OpenAI.call_args.kwargs['timeout'],120.0)
        self.assertEqual(assistant.OpenAI.call_args.kwargs['max_retries'],0)
        self.assertEqual(assistant.assistant_status()['last_camera_request']['outcome'],'success')
        self.stream.__exit__.assert_called_once()
    def test_offline(self):
        self.enable(); os.environ['JARVIS_AI_PROVIDER']='offline'
        with self.assertRaises(RuntimeError): assistant.ask_jarvis_about_camera('describe',self.url)
        assistant.OpenAI.assert_not_called()
    def test_legacy_still_separate(self):
        self.enable()
        with self.assertRaises(RuntimeError): assistant.ask_jarvis_about_image('describe',self.url)
        with self.assertRaises(RuntimeError): assistant.ask_jarvis('plan')
        assistant.OpenAI.assert_not_called()
    def test_no_fallback(self):
        self.enable(); os.environ['OPENAI_API_KEY']='fake-openai'; os.environ['JARVIS_OPENAI_FALLBACK']='1'
        self.client.chat.completions.create.side_effect=TimeoutError('secret')
        with self.assertRaisesRegex(RuntimeError,'TimeoutError') as error: assistant.ask_jarvis_about_camera('describe',self.url)
        self.assertNotIn('secret',str(error.exception)); self.client.responses.create.assert_not_called()
        self.client.chat.completions.create.assert_called_once()
    def test_bad_image(self):
        self.enable()
        for url in ('https://invalid','data:image/png;base64,abc'):
            with self.assertRaises(RuntimeError): assistant.ask_jarvis_about_camera('describe',url)
        assistant.OpenAI.assert_not_called()
    def test_truncated(self):
        self.enable(); self.chunks([self.chunk('partial','length')])
        with self.assertRaises(RuntimeError): assistant.ask_jarvis_about_camera('describe',self.url)
    def test_disconnect(self):
        self.enable(); self.chunks([self.chunk('partial',None)])
        with self.assertRaises(RuntimeError): assistant.ask_jarvis_about_camera('describe',self.url)
    def test_empty(self):
        self.enable(); self.chunks([self.chunk(None,'stop','hidden')])
        with self.assertRaises(RuntimeError): assistant.ask_jarvis_about_camera('describe',self.url)
    def test_alternate(self):
        self.enable(); os.environ['JARVIS_NVIDIA_CAMERA_MODEL']='super'
        self.assertIn('Nemotron 3.5 Super VL',assistant.ask_jarvis_about_camera('describe',self.url))
        self.assertEqual(self.client.chat.completions.create.call_args.kwargs['model'],assistant.NVIDIA_CAMERA_MODELS['super'])
        self.assertEqual(assistant.provider_model('nvidia'),assistant.NVIDIA_MODEL)
    def test_invalid_model(self):
        self.enable(); os.environ['JARVIS_NVIDIA_CAMERA_MODEL']='bad'
        with self.assertRaises(RuntimeError): assistant.ask_jarvis_about_camera('describe',self.url)
        assistant.OpenAI.assert_not_called()
    def test_text_timeout_unchanged(self):
        assistant._client('nvidia')
        self.assertEqual(assistant.OpenAI.call_args.kwargs['timeout'],60.0)
    def test_timeout_override(self):
        self.enable(); os.environ['JARVIS_NVIDIA_CAMERA_TIMEOUT']='150'
        assistant.ask_jarvis_about_camera('describe',self.url)
        self.assertEqual(assistant.OpenAI.call_args.kwargs['timeout'],150.0)

if __name__=='__main__': unittest.main()
