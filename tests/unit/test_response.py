import unittest
from copy import deepcopy
from types import MappingProxyType, SimpleNamespace
from unittest.mock import Mock, patch

from guiderails.response import prune_codex_messages


def message_item(text, phase=None):
    return {'type': 'message', 'role': 'assistant', 'phase': phase,
            'content': [{'type': 'output_text', 'text': text}]}


class ResponsePruningTests(unittest.TestCase):
    def prune(self, message, api_mode='codex_responses', engine=None):
        with patch('guiderails.response.import_module', return_value=SimpleNamespace(NormalizedResponse=SimpleNamespace)):
            return prune_codex_messages(message, api_mode=api_mode,
                                        engine=engine or Mock(inspect=Mock(return_value=[])), snapshot=object())

    def test_prunes_whole_final_candidate_but_preserves_safe_commentary_and_opaque_data(self):
        safe = message_item('safe progress', 'commentary')
        data = {'codex_message_items': [safe, message_item('금'), message_item('지', 'final_answer')],
                'codex_reasoning_items': [{'type': 'reasoning', 'encrypted_content': 'opaque'}],
                'reasoning_details': [{'signature': 'signed', 'text': '금지'}], 'unknown': 'untouched'}
        message = SimpleNamespace(provider_data=deepcopy(data), tool_calls=[{'id': 'call-1'}])
        self.assertEqual(self.prune(message), ('removed', 2))
        self.assertEqual(message.provider_data, dict(data, codex_message_items=[safe]))
        self.assertEqual(message.tool_calls, [{'id': 'call-1'}])

    def test_matching_plain_commentary_is_pruned_without_touching_reasoning(self):
        engine = Mock(inspect=Mock(return_value=[object()]))
        message = SimpleNamespace(provider_data={'codex_message_items': [message_item('금지', 'commentary')]})
        self.assertEqual(self.prune(message, engine=engine), ('removed', 1))
        self.assertEqual(message.provider_data['codex_message_items'], [])

    def test_unknown_or_immutable_metadata_is_not_partially_changed(self):
        for bad in (dict(message_item('금지'), encrypted_content='opaque'),
                    dict(message_item('금지'), phase='unknown'),
                    dict(message_item('금지'), content=[{'type': 'opaque', 'text': '금지'}])):
            message = SimpleNamespace(provider_data={'codex_message_items': [message_item('금지'), bad]})
            before = deepcopy(message.provider_data)
            with self.subTest(bad=bad):
                self.assertEqual(self.prune(message), ('unsupported', 0))
                self.assertEqual(message.provider_data, before)
        for data in (MappingProxyType({'codex_message_items': []}), {'codex_message_items': ()}):
            with self.subTest(data=data):
                self.assertEqual(self.prune(SimpleNamespace(provider_data=data)), ('unsupported', 0))

    def test_missing_metadata_and_unsupported_runtime_are_not_removal_success(self):
        for data in (None, {}, {'codex_message_items': []}):
            self.assertEqual(self.prune(SimpleNamespace(provider_data=data)), ('not_present', 0))
        self.assertEqual(self.prune(SimpleNamespace(provider_data={}), api_mode='chat_completions'), ('unsupported', 0))
        self.assertEqual(self.prune(object()), ('unsupported', 0))

    def test_inspection_failure_does_not_partially_prune(self):
        message = SimpleNamespace(provider_data={'codex_message_items': [message_item('금지'), message_item('progress', 'commentary')]})
        before = deepcopy(message.provider_data)
        with self.assertRaisesRegex(RuntimeError, 'fixture'):
            self.prune(message, engine=Mock(inspect=Mock(side_effect=RuntimeError('fixture'))))
        self.assertEqual(message.provider_data, before)

    def test_split_commentary_parts_are_inspected_as_one_and_safe_analysis_survives(self):
        split = message_item('', 'commentary')
        split['content'] = [{'type': 'output_text', 'text': '금'},
                            {'type': 'output_text', 'text': '지', 'annotations': []}]
        safe = message_item('safe', 'analysis')
        engine = Mock(inspect=Mock(side_effect=lambda text, **kwargs: [object()] if text == '금지' else []))
        message = SimpleNamespace(provider_data={'codex_message_items': [split, safe, message_item('final', 'final')]})
        self.assertEqual(self.prune(message, engine=engine), ('removed', 2))
        self.assertEqual(message.provider_data['codex_message_items'], [safe])
        self.assertEqual([call.args[0] for call in engine.inspect.call_args_list], ['금지'])

    def test_matching_analysis_is_not_inspected_or_pruned_by_response_rules(self):
        analysis = message_item('금지', 'analysis')
        final = message_item('금지', 'final')
        engine = Mock(inspect=Mock(return_value=[object()]))
        message = SimpleNamespace(provider_data={'codex_message_items': [analysis, final]})
        self.assertEqual(self.prune(message, engine=engine), ('removed', 1))
        self.assertEqual(message.provider_data['codex_message_items'], [analysis])
        engine.inspect.assert_not_called()

    def test_unknown_later_item_is_rejected_without_mutation(self):
        engine = Mock(inspect=Mock(return_value=[]))
        data = {'codex_message_items': [message_item('safe', 'commentary'),
                                       dict(message_item('final'), unknown='opaque')]}
        message = SimpleNamespace(provider_data=deepcopy(data))
        self.assertEqual(self.prune(message, engine=engine), ('unsupported', 0))
        self.assertEqual(message.provider_data, data)
        engine.inspect.assert_called_once()

    def test_immutable_item_and_part_are_rejected_without_changing_other_items(self):
        for bad in (MappingProxyType(message_item('final')),
                    dict(message_item('final'), content=[MappingProxyType({'type': 'output_text', 'text': 'final'})])):
            items = [message_item('final'), bad]
            message = SimpleNamespace(provider_data={'codex_message_items': items})
            with self.subTest(bad=bad):
                self.assertEqual(self.prune(message), ('unsupported', 0))
                self.assertIs(message.provider_data['codex_message_items'], items)
