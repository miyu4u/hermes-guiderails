"""Offline reasoning acceptance against native Hermes intake and SQLite."""
from contextlib import contextmanager
from copy import deepcopy
import importlib
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from guiderails.session import LegacySessionAdapter, SessionAdapter, SessionStorage

from audit_support import wait_export
from e2e import test_core_integration as core


@unittest.skipUnless(core.CORE_AVAILABLE, 'requires the native Hermes runtime')
class ReasoningTests(unittest.TestCase):
    def test_reasoning_outbox_recovers_and_coalesces_host_errors(self):
        with self.fixture('reasoning: {enabled: true}\nlogging: {max_outbox: 2}\n') as (_, _, runtime):
            store = runtime.manager.store
            for _ in range(2):
                store.record_event('reasoning_checked', {'decision': 'old'})
            runtime._reasoning_support = 'unsupported_host'
            with patch.object(store, 'record_event', wraps=store.record_event) as record:
                for index in range(10000):
                    runtime.inspect_response_reasoning(assistant_message=object(), session_id=str(index))
                self.assertEqual(record.call_count, 1)
            status = json.loads(runtime.manage('status'))['status']
            self.assertEqual(status['reasoning_host_repeats'], 9999)
            self.assertEqual([e['decision'] for e in store.report()].count('unsupported_host'), 1)
            runtime._reasoning_support = 'unsupported_isolation'
            runtime.inspect_response_reasoning(assistant_message=object())
            self.assertEqual(store.report()[-1]['decision'], 'unsupported_isolation')
            self.assertEqual(json.loads(runtime.manage('status'))['status']['reasoning_host_repeats'], 0)

    def test_reasoning_outbox_batches_stream(self):
        with self.fixture('reasoning: {enabled: true}\nlogging: {max_outbox: 2}\n') as (_, _, runtime):
            for _ in range(5):
                runtime.observe_reasoning_delta(kind='reasoning', delta='x')
            runtime.inspect_response_reasoning()
            wait_export(runtime.manager)
            self.assertEqual(runtime.manager.store.outbox_count(), 0)
            self.assertEqual(len(runtime.manager.store.report()), 2)
            self.assertEqual(runtime.manager.store.report()[-1]['decision'], 'payload_unavailable')

    def fixture(self, *args, **kwargs):
        return core.CoreIntegrationTests().fixture(*args, **kwargs)

    def patterns(self):
        return core.document(core.rule(scopes=['assistant.reasoning']))

    @contextmanager
    def agent(self, responses, *, db=None):
        AIAgent = importlib.import_module('run_agent').AIAgent
        requests = []

        def create(**kwargs):
            requests.append(deepcopy(kwargs))
            return responses[len(requests) - 1]

        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)), close=lambda: None)
        with patch('model_tools.get_tool_definitions', return_value=[]), patch('model_tools.check_toolset_requirements', return_value={}):
            agent = AIAgent(model='gpt-4o', provider='openai', api_mode='chat_completions',
                            base_url='https://api.openai.com/v1', api_key='fixture-token', quiet_mode=True,
                            max_iterations=4, skip_context_files=True, skip_memory=True,
                            **(db.agent_kwargs() if db else {}))
            agent._create_request_openai_client = lambda *args, **kwargs: client
            agent._close_request_openai_client = lambda *args, **kwargs: None
            agent._cleanup_task_resources = lambda task_id: None
            agent._save_trajectory = lambda *args, **kwargs: None
            if db is None:
                agent._persist_session = lambda messages, history=None: None
            try:
                yield agent, requests
            finally:
                agent.close()

    def response(self, *, text: str | None = '최종 답변', reasoning: str | None = '금지',
                 copy: str | None = '금지', calls=None):
        message = SimpleNamespace(content=text, reasoning=reasoning, reasoning_content=copy, tool_calls=calls)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason='tool_calls' if calls else 'stop')],
                               usage=None, model='gpt-4o')

    def inspect(self, runtime, message, **metadata):
        runtime.inspect_response_reasoning(assistant_message=message, provider='openai', api_mode='chat_completions',
                                          session_id='session', turn_id='turn', api_request_id='request',
                                          base_url='https://api.openai.com/v1', **metadata)

    def message(self, **kwargs):
        cls = importlib.import_module('agent.transports.types').NormalizedResponse
        return cls('최종 답변', None, 'stop', **kwargs)

    def test_disabled_does_not_register_observers(self):
        with self.fixture(patterns=self.patterns()) as (_, manager, runtime):
            self.assertFalse(tuple(manager.iter_hook_callbacks('post_api_request')))
            self.assertFalse(tuple(manager.iter_hook_callbacks('on_stream_delta')))

    def test_advisory_normalization_and_distinct_copies(self):
        with self.fixture('reasoning: {enabled: true, mode: advisory}\n', patterns=self.patterns()) as (_, manager, runtime):
            message = self.message(reasoning='금지', provider_data={'reasoning_content': '다른 사본'})
            with self.assertLogs(type(runtime).__module__, level='WARNING') as logs:
                self.inspect(runtime, message)
            self.assertEqual(message.reasoning, '금지')
            self.assertEqual(message.reasoning_content, '다른 사본')
            self.assertIn('fixture.forbidden', str(logs.output))
            event, = runtime.manager.store.report(session_id='session')
            self.assertEqual(event['decision'], 'warned_allowed')
            self.assertEqual(event['surface'], 'assistant.reasoning')
            self.assertEqual(event['rule_ids'], ['fixture.forbidden'])
            self.assertNotIn('금지', json.dumps(event, ensure_ascii=False))

    def test_strict_native_sqlite_reopen_followup_and_reload(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (home, manager, runtime):
            self.assertEqual(runtime._reasoning_support, 'supported')
            db = SessionStorage(LegacySessionAdapter(), SessionAdapter(), home=home)
            try:
                with self.agent([self.response()], db=db) as (agent, requests):
                    result = agent.run_conversation('응답')
                    session = agent.session_id
                self.assertEqual(result['final_response'], '최종 답변')
                self.assertNotIn('금지', json.dumps(result, ensure_ascii=False))
            finally:
                db.close()
            db = SessionStorage(LegacySessionAdapter(), SessionAdapter(), home=home)
            try:
                history = db.read_conversation(session)
                self.assertNotIn('금지', json.dumps(history, ensure_ascii=False))
                with self.agent([self.response(reasoning=None, copy=None)], db=db) as (agent, requests):
                    agent.session_id = session
                    result = agent.run_conversation('후속', conversation_history=history)
                self.assertNotIn('금지', json.dumps([request['messages'] for request in requests], ensure_ascii=False))
                self.assertEqual(result['final_response'], '최종 답변')
            finally:
                db.close()
            manager.unload()
            manager.discover_and_load()
            callback, = manager.iter_hook_callbacks('post_api_request')
            restored = callback.__self__
            self.assertEqual(restored._reasoning_support, 'supported')
            message = self.message(reasoning='금지', provider_data={'reasoning_content': '다른 사본'})
            self.inspect(restored, message)
            self.assertIsNone(message.reasoning)
            self.assertIsNone(message.reasoning_content)

    def test_supported_clear_empty_and_missing(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            for value in ('정상', '', None):
                with self.subTest(value=value):
                    message = self.message(reasoning=value)
                    self.inspect(runtime, message)
                    self.assertEqual(message.reasoning, value)
            self.inspect(runtime, None)
            decisions = {item['decision'] for item in runtime.manager.store.report(session_id='session')}
            self.assertTrue({'clear', 'empty', 'payload_unavailable'} <= decisions)

    def test_protected_provider_and_runtime_matrix(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            inspect_reasoning = importlib.import_module('guiderails.reasoning').inspect_reasoning
            for data in ({'reasoning_details': [{'text': '금지', 'signature': 'sig'}]},
                         {'codex_reasoning_items': [{'encrypted_content': 'opaque'}]},
                         {'anthropic_content_blocks': []}, {'custom_carrier': '금지'}):
                with self.subTest(data=data):
                    message = self.message(reasoning='금지', provider_data=deepcopy(data))
                    self.inspect(runtime, message)
                    self.assertEqual(message.reasoning, '금지')
                    self.assertEqual(message.provider_data, data)
            for support, provider, api_mode, model, expected in (
                ('unsupported_host', 'openai', 'chat_completions', '', 'unsupported_host'),
                ('unsupported_isolation', 'openai', 'chat_completions', '', 'unsupported_isolation'),
                ('supported', 'deepseek', 'chat_completions', '', 'unsupported_provider'),
                ('supported', 'openai', 'chat_completions', 'kimi-k2', 'required_echo'),
                ('supported', 'openai-codex', 'codex_responses', '', 'unsupported_provider'),
            ):
                with self.subTest(expected=expected):
                    message = self.message(reasoning='금지')
                    result = inspect_reasoning(runtime.manager.engine, message, mode='strict', support=support,
                                               provider=provider, api_mode=api_mode, model=model, base_url="https://api.openai.com/v1")
                    self.assertEqual(result.status, expected)
                    self.assertEqual(message.reasoning, '금지')

    def test_inspection_and_action_failures_preserve_candidate(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            message = self.message(reasoning='금지', provider_data={'reasoning_content': '사본'})
            with patch.object(runtime.manager.engine, 'inspect', side_effect=RuntimeError('fixture')):
                self.inspect(runtime, message)
            self.assertEqual(message.reasoning, '금지')
            cls = type(message)
            with patch.object(cls, 'reasoning_content', property(lambda self: 'retained')):
                self.inspect(runtime, message)
            self.assertEqual(message.reasoning, '금지')
            self.assertEqual(message.reasoning_content, '사본')
            decisions = {item['decision'] for item in runtime.manager.store.report(session_id='session')}
            self.assertTrue({'inspection_failed', 'action_failed'} <= decisions)
            self.assertNotIn('removed', decisions)

    def test_split_deltas_are_observed_and_not_retracted(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            for delta in ('금', '지'):
                runtime.observe_reasoning_delta(kind='reasoning', delta=delta, session_id='stream')
            message = self.message(reasoning=''.join(('금', '지')))
            self.inspect(runtime, message)
            self.assertIsNone(message.reasoning)
            events = runtime.manager.store.report(session_id='stream')
            self.assertEqual(len(events), 2)
            self.assertTrue(all(item['decision'] == 'already_emitted' for item in events))
            self.assertTrue(all(item['display_action_applied'] == 'not_retracted' for item in events))

    def test_stream_delta_audit_load_and_failure(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            for _ in range(128):
                runtime.observe_reasoning_delta(kind='reasoning', delta='금', session_id='load')
            runtime.observe_reasoning_delta(kind='content', delta='ignored', session_id='load')
            runtime.observe_reasoning_delta(kind='reasoning', delta='', session_id='load')
            events = runtime.manager.store.report(session_id='load', limit=200)
            self.assertEqual(len(events), 128)
            self.assertEqual(sum(event['displayed_chars'] for event in events), 128)
            self.assertNotIn('금', json.dumps(events, ensure_ascii=False))
            with patch.object(runtime.manager.store, 'record_event', side_effect=RuntimeError('secret delta')):
                with self.assertLogs(type(runtime).__module__, level='WARNING') as logs:
                    runtime.observe_reasoning_delta(kind='reasoning', delta='금', session_id='load')
            self.assertNotIn('secret delta', str(logs.output))
            message = self.message(reasoning='금지')
            self.inspect(runtime, message)
            self.assertIsNone(message.reasoning)

    def test_audit_failure_does_not_change_strict_action_or_support(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            message = self.message(reasoning='금지')
            with patch.object(runtime.manager.store, 'record_detection', side_effect=RuntimeError('private')):
                with self.assertLogs(type(runtime).__module__, level='WARNING') as logs:
                    self.inspect(runtime, message)
            self.assertIsNone(message.reasoning)
            self.assertEqual(runtime._reasoning_support, 'supported')
            self.assertNotIn('private', str(logs.output))
            following = self.message(reasoning='금지')
            self.inspect(runtime, following)
            self.assertIsNone(following.reasoning)

    def test_advisory_warning_survives_detection_audit_failure(self):
        with self.fixture('reasoning: {enabled: true, mode: advisory}\n', patterns=self.patterns()) as (_, manager, runtime):
            message = self.message(reasoning='금지')
            with patch.object(runtime.manager.store, 'record_detection', side_effect=RuntimeError('private')):
                with self.assertLogs(type(runtime).__module__, level='WARNING') as logs:
                    self.inspect(runtime, message)
            self.assertEqual(message.reasoning, '금지')
            self.assertIn('fixture.forbidden', str(logs.output))
            self.assertNotIn('private', str(logs.output))

    def test_reload_rechecks_host_support(self):
        types = importlib.import_module('agent.transports.types')
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            self.assertEqual(runtime._reasoning_support, 'supported')
            manager.unload()
            with patch.object(types, 'NormalizedResponse', None):
                manager.discover_and_load()
            callback, = manager.iter_hook_callbacks('post_api_request')
            restored = callback.__self__
            self.assertEqual(restored._reasoning_support, 'unsupported_host')
            message = self.message(reasoning='금지')
            self.inspect(restored, message)
            self.assertEqual(message.reasoning, '금지')
            event, = restored.manager.store.report(session_id='session')
            self.assertEqual(event['decision'], 'unsupported_host')

    def test_provider_layout_support_is_independent_of_inspection_outcome(self):
        reasoning = importlib.import_module('guiderails.reasoning')
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            metadata = dict(support='supported', provider='openai', api_mode='chat_completions',
                            model='', base_url='https://api.openai.com/v1')
            for value, expected in (('', 'empty'), ('정상', 'clear'), ('금지', 'removed')):
                with self.subTest(value=value):
                    message = self.message(reasoning=value, provider_data={'refusal': None})
                    result = reasoning.inspect_reasoning(runtime.manager.engine, message, mode='strict', **metadata)
                    self.assertEqual(result.status, expected)
                    self.assertEqual(message.reasoning, None if expected == 'removed' else value)
                    self.assertEqual(message.provider_data, {'refusal': None})
            for data, expected in (({'reasoning_content': ['금지']}, 'unsupported_layout'),
                                   ({'reasoning_details': []}, 'protected_payload'),
                                   ({'refusal': None, 'unknown': None}, 'protected_payload')):
                with self.subTest(data=data):
                    message = self.message(reasoning='금지', provider_data=deepcopy(data))
                    result = reasoning.inspect_reasoning(runtime.manager.engine, message, mode='strict', **metadata)
                    self.assertEqual(result.status, expected)
                    self.assertEqual(message.reasoning, '금지')
                    self.assertEqual(message.provider_data, data)

    def test_tool_calls_results_and_final_reply_survive(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}\n', patterns=self.patterns()) as (_, manager, runtime):
            types = importlib.import_module('agent.transports.types')
            calls = [types.ToolCall(id='call', name='fixture_tool', arguments='{}')]
            message = types.NormalizedResponse('최종 답변', calls, 'tool_calls', reasoning='금지',
                                               provider_data={'reasoning_content': '사본', 'refusal': None})
            self.inspect(runtime, message)
            self.assertIs(message.tool_calls, calls)
            self.assertEqual(message.content, '최종 답변')
            self.assertEqual(message.finish_reason, 'tool_calls')
            self.assertIsNone(message.reasoning)
            history = [{'role': 'assistant', 'content': message.content, 'tool_calls': calls},
                       {'role': 'tool', 'tool_call_id': 'call', 'content': '도구 결과'}]
            self.assertEqual(history[-1]['content'], '도구 결과')

    def test_unicode_normalization_matches_without_rewriting_advisory(self):
        import unicodedata
        with self.fixture('reasoning: {enabled: true, mode: advisory}' + chr(10), patterns=self.patterns()) as (_, manager, runtime):
            text = unicodedata.normalize('NFD', '금지')
            message = self.message(reasoning=text)
            self.inspect(runtime, message)
            self.assertEqual(message.reasoning, text)
            event, = runtime.manager.store.report(session_id='session')
            self.assertEqual(event['decision'], 'warned_allowed')

    def test_host_isolation_and_live_response_checks(self):
        host_status = importlib.import_module('guiderails.reasoning').host_status
        isolation = importlib.import_module('hermes_cli.plugin_isolation')
        types = importlib.import_module('agent.transports.types')
        with self.fixture('reasoning: {enabled: true, mode: strict}' + chr(10), patterns=self.patterns()) as (_, manager, runtime):
            self.assertEqual(host_status(), 'supported')
            with patch.object(isolation, 'isolation_mode', return_value='host'):
                self.assertEqual(host_status(), 'unsupported_isolation')
            with patch.object(types, 'NormalizedResponse', None):
                self.assertEqual(host_status(), 'unsupported_host')
            with patch.object(types.NormalizedResponse, 'reasoning_content', property(lambda self: 'stale')):
                self.assertEqual(host_status(), 'unsupported_host')

    def test_unverified_endpoint_and_layout_are_preserved(self):
        inspect_reasoning = importlib.import_module('guiderails.reasoning').inspect_reasoning
        with self.fixture('reasoning: {enabled: true, mode: strict}' + chr(10), patterns=self.patterns()) as (_, manager, runtime):
            for message, endpoint, expected in (
                (self.message(reasoning='금지'), 'https://custom.invalid/v1', 'unsupported_provider'),
                (self.message(reasoning={'text': '금지'}), 'https://api.openai.com/v1', 'unsupported_layout'),
                (SimpleNamespace(reasoning='금지'), 'https://api.openai.com/v1', 'unsupported_object'),
            ):
                with self.subTest(expected=expected):
                    original = deepcopy(message.reasoning)
                    outcome = inspect_reasoning(runtime.manager.engine, message, mode='strict', support='supported',
                                                provider='openai', api_mode='chat_completions', base_url=endpoint)
                    self.assertEqual(outcome.status, expected)
                    self.assertEqual(message.reasoning, original)

    def test_native_tool_execution_and_result_replay(self):
        with self.fixture('reasoning: {enabled: true, mode: strict}' + chr(10), patterns=self.patterns()) as (home, manager, runtime):
            target = home / 'result.txt'
            call = SimpleNamespace(id='write-call', type='function', function=SimpleNamespace(
                name='write_file', arguments=json.dumps({'path': str(target), 'content': '도구 산출물'})))
            responses = [self.response(text=None, calls=[call]), self.response()]
            with self.agent(responses) as (agent, requests):
                agent.valid_tool_names = {'write_file'}
                result = agent.run_conversation('파일 작성과 응답')
            self.assertEqual(target.read_text(), '도구 산출물')
            self.assertEqual(result['final_response'], '최종 답변')
            tool_results = [row for row in result['messages'] if row['role'] == 'tool']
            self.assertEqual(len(tool_results), 1)
            self.assertEqual(tool_results[0]['tool_call_id'], 'write-call')
            self.assertNotIn('금지', json.dumps(result, ensure_ascii=False))
            replay = requests[1]['messages']
            self.assertTrue(any(row['role'] == 'tool' for row in replay))
            self.assertNotIn('금지', json.dumps(replay, ensure_ascii=False))