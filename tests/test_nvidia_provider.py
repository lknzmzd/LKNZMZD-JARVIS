import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
import assistant
from jarvis.intelligence.ai_privacy import classify_privacy


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'NVIDIA_API_KEY':'fake-nvidia-key','OPENAI_API_KEY':'fake-openai-key', 'JARVIS_AI_PROVIDER':'nvidia', 'JARVIS_OPENAI_FALLBACK':'0', 'JARVIS_NVIDIA_THINKING':'1'}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.sdk = patch.object(assistant, 'OpenAI', MagicMock())
        self.sdk.start()
        self.addCleanup(self.sdk.stop)

    def test_nvidia_payload_and_no_reasoning_leak(self):
        client = assistant.OpenAI.return_value.__enter__.return_value
        client.chat.completions.create.return_value = SimpleNamespace(choices=[SimpleNamespace(finish_reason='stop',message=SimpleNamespace(content='Final answer',reasoning_content='private reasoning'))])
        self.assertEqual(assistant.ask_text('Explain recursion'), 'Final answer')
        self.assertEqual(assistant.last_text_provider(), 'nvidia')
        self.assertEqual(assistant.OpenAI.call_args.kwargs['base_url'], assistant.NVIDIA_URL)
        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request['model'], assistant.NVIDIA_MODEL)
        self.assertEqual(request['messages'][1]['content'], 'Explain recursion')
        self.assertTrue(request['extra_body']['chat_template_kwargs']['enable_thinking'])
        client.responses.create.assert_not_called()

    def test_nvidia_only_key(self):
        os.environ.pop('OPENAI_API_KEY')
        self.assertTrue(assistant.assistant_is_available())
        self.assertFalse(assistant.vision_is_available())
        self.assertEqual(assistant.assistant_status()['preferred_provider'], 'nvidia')

    def test_private_input_never_calls_cloud(self):
        for query in ('What is my camera status?', 'My API key is abc', 'Email a@b.com', 'nvapi-1234567890123456'):
            with self.assertRaises(RuntimeError): assistant.ask_text(query)
        assistant.OpenAI.assert_not_called()
        self.assertTrue(classify_privacy('door lock')['private'])

    def test_failure_no_fallback_and_no_leaked_exception(self):
        with patch.object(assistant, '_request_text', side_effect=ValueError('fake-nvidia-key')) as req:
            with self.assertRaises(RuntimeError) as error: assistant.ask_text('Explain recursion')
            self.assertNotIn('fake-nvidia-key', str(error.exception))
            self.assertEqual(req.call_count, 1)

    def test_opt_in_fallback(self):
        os.environ['JARVIS_OPENAI_FALLBACK']='1'
        with patch.object(assistant, '_request_text', side_effect=[TimeoutError(), 'answer']) as req:
            self.assertEqual(assistant.ask_text('Explain recursion'), 'answer')
            self.assertEqual([x.args[0] for x in req.call_args_list], ['nvidia','openai'])
            self.assertEqual(assistant.last_text_provider(), 'openai')

    def test_explicit_probe_never_falls_back(self):
        os.environ['JARVIS_OPENAI_FALLBACK']='1'
        with patch.object(assistant, '_request_text', side_effect=TimeoutError()) as req:
            with self.assertRaises(RuntimeError): assistant.ask_text('Explain recursion', provider='nvidia')
            self.assertEqual(req.call_count,1)

    def test_empty_or_truncated_response(self):
        client = assistant.OpenAI.return_value.__enter__.return_value
        for reason, content in [('length','partial'), ('stop',None)]:
            client.chat.completions.create.return_value=SimpleNamespace(choices=[SimpleNamespace(finish_reason=reason,message=SimpleNamespace(content=content))])
            with self.assertRaises(RuntimeError): assistant.ask_text('Explain recursion')

    def test_auto_and_offline(self):
        os.environ['JARVIS_AI_PROVIDER']='auto'
        self.assertEqual(assistant.provider_order(), ['nvidia'])
        os.environ.pop('NVIDIA_API_KEY')
        self.assertEqual(assistant.provider_order(), ['openai'])
        os.environ['JARVIS_AI_PROVIDER']='offline'
        self.assertFalse(assistant.assistant_is_available())
        self.assertFalse(assistant.vision_is_available())

    def test_vision_uses_openai_not_nvidia(self):
        client=assistant.OpenAI.return_value.__enter__.return_value
        client.responses.create.return_value=SimpleNamespace(output_text='image answer')
        self.assertEqual(assistant.ask_jarvis_about_image('What is visible?','data:image/png;base64,abc'), 'image answer')
        self.assertNotIn('base_url',assistant.OpenAI.call_args.kwargs)
        client.chat.completions.create.assert_not_called()

    def test_brain_uses_only_query_and_blocks_private(self):
        from jarvis.intelligence import agent_brain
        ctx={'memory_hits':[{'text':'LOCAL SECRET'}], 'runtime':{}, 'skills':{}, 'knowledge':{}}
        with patch.multiple(agent_brain, direct_answer=MagicMock(return_value=None), answer_question=MagicMock(return_value={'answered':False}), build_brain_context=MagicMock(return_value=ctx), remember_fact=MagicMock(), smart_offline_answer=MagicMock(return_value='offline')):
            with patch.object(assistant, '_request_text', return_value='cloud answer') as req:
                self.assertIn('Nemotron 3 Ultra',agent_brain.think('Explain recursion'))
                self.assertEqual(req.call_args.args[1], 'Explain recursion')
                self.assertNotIn('LOCAL SECRET',str(req.call_args))
                self.assertEqual(agent_brain.think('Describe my camera'), 'offline')
                self.assertEqual(req.call_count,1)

    def test_health_nvidia_only(self):
        import runtime_health
        os.environ.pop('OPENAI_API_KEY')
        self.assertTrue(runtime_health._assistant_ready())

if __name__ == '__main__': unittest.main()
