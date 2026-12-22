import unittest

from guiderails.config import RuntimeConfig
from guiderails.rules import PatternError


class ConfigTests(unittest.TestCase):
    def test_profile_byte_limits(self):
        config = RuntimeConfig.from_yaml('schema_version: 1')
        self.assertEqual(config.limits.max_document_bytes, 1024 ** 2)
        logging = config.as_dict()['logging']
        self.assertEqual(logging['max_audit_bytes'], 64 * 1024 ** 2)
        self.assertEqual(logging['max_database_bytes'], 512 * 1024 ** 2)
        for section, key in [('limits', 'max_document_bytes'), ('logging', 'max_audit_bytes'),
                             ('logging', 'max_database_bytes')]:
            for invalid in ['0', '-1', 'true', '1048576.0', '"1048576"', 'null']:
                with self.subTest(key=key, value=invalid), self.assertRaises(PatternError):
                    RuntimeConfig.from_yaml(f'schema_version: 1\n{section}: {{{key}: {invalid}}}')

    def test_max_rejections_requires_a_nonnegative_integer(self):
        self.assertEqual(RuntimeConfig.from_yaml('schema_version: 1').max_rejections, 3)
        for value in (0, 1, 3):
            with self.subTest(value=value):
                config = RuntimeConfig.from_yaml(f'schema_version: 1\nmax_rejections: {value}')
                self.assertEqual(config.max_rejections, value)
        for value in ('-1', 'true', '1.0', '"3"', 'null'):
            with self.subTest(value=value), self.assertRaises(PatternError):
                RuntimeConfig.from_yaml(f'schema_version: 1\nmax_rejections: {value}')

    def test_defaults_and_explicit_settings(self):
        config = RuntimeConfig.from_yaml('schema_version: 1')
        self.assertEqual((config.mode, config.effect_policy), ('strict', 'pattern'))
        self.assertFalse(config.response_enabled)
        self.assertEqual(config.limits.regex_timeout_ms, 20)
        self.assertEqual(config.as_dict()['logging']['excerpt_retention_days'], 1)
        config = RuntimeConfig.from_yaml('schema_version: 1\nmode: observe\neffect_policy: verified')
        self.assertEqual((config.mode, config.effect_policy), ('observe', 'verified'))

    def test_response_enablement_requires_a_boolean(self):
        config = RuntimeConfig.from_yaml('schema_version: 1\nresponse: {enabled: true, mode: observe}')
        self.assertTrue(config.response_enabled)
        self.assertEqual(config.mode, 'strict')
        self.assertTrue(RuntimeConfig.from_yaml('schema_version: 1\nmode: observe\nresponse: {enabled: true}').response_enabled)
        for setting in ('{enabled: "true"}', '{enabled: 1}', '{enabled: null}', '{scope: assistant.text}'):
            with self.subTest(setting=setting), self.assertRaises(PatternError):
                RuntimeConfig.from_yaml(f'schema_version: 1\nresponse: {setting}')

    def test_response_mode_inherits_or_overrides_profile_mode(self):
        for text, mode in (('response: {enabled: true}', 'strict'),
                           ('mode: observe\nresponse: {enabled: true, mode: strict}', 'strict'),
                           ('mode: observe\nresponse: {enabled: true}', 'observe'),
                           ('response: {enabled: true, mode: observe}', 'observe')):
            with self.subTest(text=text):
                config = RuntimeConfig.from_yaml('schema_version: 1\n' + text)
                self.assertTrue(config.response_enabled)
                self.assertEqual(config.response_mode, mode)

    def test_invalid_and_unbounded_configuration_is_rejected(self):
        for text in ('schema_version: 2', 'schema_version: 1\nunknown: 3',
                     'schema_version: 1\nmode: unknown',
                     'schema_version: 1\nlogging: {max_outbox: 1}',
                     'schema_version: 1\nlogging: {max_outbox: 0}',
                     'schema_version: 1\nlimits: {max_hits: 10001}',
                     'schema_version: 1\nlimits: {regex_timeout_ms: 0}',
                     'schema_version: 1\nlimits: {regex_timeout_ms: .nan}',
                     'schema_version: 1\nretry: {max_retries: true}',
                     'schema_version: 1\nsemantic: {enabled: true}',
                     'schema_version: 1\nmode: strict\nmode: observe',
                     'schema_version: 1\n' + ' ' * 65536):
            with self.subTest(text=text[:80]), self.assertRaises(PatternError):
                RuntimeConfig.from_yaml(text)

    def test_minimum_outbox_capacity_is_accepted(self):
        config = RuntimeConfig.from_yaml('schema_version: 1\nlogging: {max_outbox: 2}')
        self.assertEqual(config.as_dict()['logging']['max_outbox'], 2)

    def test_returned_configuration_is_detached(self):
        config = RuntimeConfig.from_yaml('schema_version: 1')
        config.as_dict()['limits']['max_hits'] = 1
        self.assertEqual(config.limits.max_hits, 10000)

    def test_missing_or_malformed_guidance_templates_use_defaults(self):
        args = ('sample.rule', 'Sample rule.', 'Try again.')
        with self.assertNoLogs('guiderails.guidance', level='ERROR'):
            default = RuntimeConfig.from_yaml('schema_version: 1').guidance.correction(*args)
        for setting in (
            'null', '[unexpected]',
            '{correction: 5}', '{correction: " "}',
            '{correction: "{rule_id} {description} {instruction} {continuation"}',
            '{correction: "{rule_id} {description} {instruction}"}',
            '{correction: "{rule_id} {description} {instruction} {continuation} {extra}"}',
            '{correction: "{rule_id.upper} {description} {instruction} {continuation}"}',
            '{correction: "{rule_id} {description!r} {instruction:>50} {continuation}"}',
            '{unknown: "ignored"}',
        ):
            with self.subTest(setting=setting), self.assertLogs('guiderails.guidance', level='ERROR') as logs:
                config = RuntimeConfig.from_yaml(f'schema_version: 1\nguidance_templates: {setting}')
                self.assertEqual(config.guidance.correction(*args), default)
                self.assertEqual(len(logs.records), 1)
                self.assertEqual(logs.records[0].levelname, 'ERROR')
