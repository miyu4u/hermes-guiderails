"""Validated v1 profile settings."""
from dataclasses import dataclass
from functools import cached_property
import json

import jsonschema

from .fileio import FileIOError, read_text
from .guidance import DEFAULT_GUIDANCE, GuidanceFactory, validate_templates


MAX_CONFIG_BYTES = 64 * 1024
MAX_RECORD_BYTES = 256 * 1024 * 1024
MIN_DATABASE_BYTES = 1024 * 1024
INTEGER_LIMITS = {'max_candidate_bytes': 16777216, 'max_document_bytes': 16777216,
                  'max_rules': 1000, 'max_pattern_chars': 4096, 'max_hits': 10000}
LIMIT_DEFAULTS = {
    'max_candidate_bytes': 1048576, 'max_document_bytes': 1048576,
    'max_rules': 1000, 'max_pattern_chars': 4096, 'max_hits': 10000,
    'regex_timeout_ms': 20, 'max_inspection_ms': 1000,
    'compile_timeout_seconds': 2, 'diff_timeout_ms': 1000,
}
DEFAULTS = {
    'schema_version': 1, 'mode': 'strict', 'effect_policy': 'pattern', 'context_mode': 'discard',
    'max_rejections': 3,
    'response': {'enabled': False, 'mode': None},
    'display': {'on_interrupt': 'mark'},
    'retry': {'max_retries': 3, 'max_turn_retries': 6, 'max_session_blocks': 3,
              'max_elapsed_seconds': 120},
    'limits': LIMIT_DEFAULTS,
    'logging': {'rotate_bytes': 10485760, 'rotate_utc_daily': True, 'retention_days': 30,
                'max_audit_bytes': 64 * 1024 * 1024, 'max_database_bytes': 512 * 1024 * 1024,
                'max_archive_bytes': 209715200, 'excerpts': False, 'max_outbox': 10000,
                'excerpt_chars': 160, 'excerpt_retention_days': 1},
    'reasoning': {'enabled': False, 'mode': 'advisory'},
    'semantic': {'enabled': False},
    'guidance_templates': {},
}


def object_schema(properties, required=()):
    return {'type': 'object', 'additionalProperties': False, 'properties': properties, 'required': list(required)}


def positive_integer(maximum):
    return {'type': 'integer', 'minimum': 1, 'maximum': maximum}


CONFIG_SCHEMA = object_schema({
    'schema_version': {'type': 'integer', 'const': 1},
    'mode': {'enum': ['strict', 'observe']},
    'effect_policy': {'enum': ['pattern', 'verified']},
    'max_rejections': {'type': 'integer', 'minimum': 0},
    'response': object_schema({'enabled': {'type': 'boolean'}, 'mode': {'enum': ['strict', 'observe']}}),
    'context_mode': {'enum': ['discard', 'keep']},
    'display': object_schema({'on_interrupt': {'enum': ['mark', 'retract']}}),
    'retry': object_schema({'max_retries': {'type': 'integer', 'minimum': 0, 'maximum': 100},
                            'max_turn_retries': {'type': 'integer', 'minimum': 0, 'maximum': 1000},
                            'max_session_blocks': {'type': 'integer', 'minimum': 0, 'maximum': 100},
                            'max_elapsed_seconds': {'type': 'number', 'exclusiveMinimum': 0, 'maximum': 86400}}),
    'limits': object_schema({name: (positive_integer(INTEGER_LIMITS[name]) if name in INTEGER_LIMITS
                                   else {'type': 'number', 'exclusiveMinimum': 0, 'maximum': 60000}) for name in LIMIT_DEFAULTS}),
    'logging': object_schema({'rotate_bytes': positive_integer(1073741824), 'rotate_utc_daily': {'type': 'boolean'},
                              'max_audit_bytes': positive_integer(10737418240),
                              'max_database_bytes': {'type': 'integer', 'minimum': MIN_DATABASE_BYTES,
                                                     'maximum': 1099511627776},
                              'retention_days': positive_integer(3650), 'max_archive_bytes': positive_integer(10737418240),
                              'excerpts': {'type': 'boolean'},
                              'max_outbox': {'type': 'integer', 'minimum': 2, 'maximum': 1000000},
                              'excerpt_chars': positive_integer(1024), 'excerpt_retention_days': positive_integer(30)}),
    'reasoning': object_schema({'enabled': {'type': 'boolean'}, 'mode': {'enum': ['advisory', 'strict']}}),
    'semantic': object_schema({'enabled': {'const': False}}),
    # Invalid overrides fall back individually instead of rejecting the profile.
    'guidance_templates': {},
}, required=['schema_version']) | {'$schema': 'https://json-schema.org/draft/2020-12/schema'}


@dataclass(frozen=True)
class RuntimeConfig:
    document: str

    @classmethod
    def from_profile(cls, root):
        from .rules import PatternError

        if any(path.is_symlink() for path in (root, *root.parents)):
            raise PatternError('symlink_management_root')
        try:
            text = read_text(root / 'config.yaml', MAX_CONFIG_BYTES)
        except FileNotFoundError:
            text = 'schema_version: 1'
        except (FileIOError, OSError, UnicodeError) as exc:
            raise PatternError('invalid_profile_config_path') from exc
        return cls.from_yaml(text)

    @classmethod
    def from_yaml(cls, text):
        from .rules import PatternError, load_yaml

        value = load_yaml(text, max_bytes=MAX_CONFIG_BYTES)
        try:
            jsonschema.Draft202012Validator(CONFIG_SCHEMA).validate(value)
            for section in ('limits', 'logging'):
                for name, setting in value.get(section, {}).items():
                    if CONFIG_SCHEMA['properties'][section]['properties'][name]['type'] == 'integer' and type(setting) is not int:
                        raise ValueError('integer_setting_required')
            if 'max_rejections' in value and type(value['max_rejections']) is not int:
                raise ValueError('max_rejections_must_be_integer')
            merged = json.loads(json.dumps(DEFAULTS))
            for key, setting in value.items():
                if key == 'guidance_templates':
                    merged[key] = validate_templates(setting)
                elif isinstance(setting, dict):
                    merged[key].update(setting)
                else:
                    merged[key] = setting
            document = json.dumps(merged, allow_nan=False, sort_keys=True)
        except (jsonschema.ValidationError, ValueError) as exc:
            raise PatternError('invalid_runtime_config') from exc
        return cls(document)

    def as_dict(self):
        return json.loads(self.document)

    @cached_property
    def guidance(self):
        overrides = self.as_dict()['guidance_templates']
        return GuidanceFactory(overrides) if overrides else DEFAULT_GUIDANCE

    @property
    def limits(self):
        from .engine import Limits

        return Limits(**self.as_dict()['limits'])

    @property
    def mode(self):
        return self.as_dict()['mode']

    @property
    def effect_policy(self):
        return self.as_dict()['effect_policy']

    @property
    def max_rejections(self):
        return self.as_dict()['max_rejections']

    @property
    def reasoning(self):
        return self.as_dict()['reasoning']

    @property
    def response_enabled(self):
        return self.as_dict()['response']['enabled']

    @property
    def response_mode(self):
        return self.as_dict()['response']['mode'] or self.mode

    @property
    def context_mode(self):
        return self.as_dict()['context_mode']

    @property
    def display_on_interrupt(self):
        return self.as_dict()['display']['on_interrupt']

    @property
    def max_retries(self):
        return self.as_dict()['retry']['max_retries']

    @property
    def max_session_blocks(self):
        return self.as_dict()['retry']['max_session_blocks']

    @property
    def max_turn_retries(self):
        return self.as_dict()['retry']['max_turn_retries']
