import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from phowhisper import pipeline, rescorer


class ContextSmoke(unittest.TestCase):
    def test_fast_default_and_explicit_baseline(self):
        model = Mock()
        model.transcribe.return_value = {'text': ' ok '}
        with patch.object(pipeline, 'get_model', return_value=model):
            self.assertEqual(pipeline.transcribe('unused'), 'ok')
            self.assertFalse(model.transcribe.call_args.kwargs['condition_on_previous_text'])
            pipeline.transcribe('unused', condition_on_previous_text=True)
            self.assertTrue(model.transcribe.call_args.kwargs['condition_on_previous_text'])

    def test_prompt_tail_budget_and_empty(self):
        tokenizer = SimpleNamespace(encode=lambda text: list(range(len(text))))
        with patch.object(rescorer.whisper.tokenizer, 'get_tokenizer', return_value=tokenizer):
            model = SimpleNamespace(is_multilingual=True, num_languages=99,
                                    dims=SimpleNamespace(n_text_ctx=448))
            self.assertEqual(rescorer.previous_prompt('x'*500, model), list(range(278, 501)))
            self.assertIsNone(rescorer.previous_prompt('', model))

    def test_rescore_prompt_forwarding(self):
        with patch.object(pipeline, 'get_model', return_value=object()), \
                patch.object(rescorer, 'rescore_audio', return_value='accepted') as decode:
            self.assertEqual(pipeline.transcribe('unused', rescore=True, previous_text='context',
                                                 condition_on_previous_text=True), 'accepted')
            self.assertEqual(decode.call_args.kwargs['previous_text'], 'context')

    def test_rescore_context_disabled_by_default_and_explicitly(self):
        with patch.object(pipeline, 'get_model', return_value=object()), \
                patch.object(rescorer, 'rescore_audio', return_value='accepted') as decode:
            for options in ({}, {'condition_on_previous_text': False}):
                pipeline.transcribe('unused', rescore=True, previous_text='ignored', **options)
                self.assertNotIn('previous_text', decode.call_args.kwargs)


if __name__ == '__main__':
    unittest.main()
