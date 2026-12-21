"""Version-bound, live response handling for opt-in reasoning inspection."""
import hashlib
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path

SCOPE = 'assistant.reasoning'
HERMES_SHA = 'a428f5344f777ccafe389c79d5b09384abef1437'
# These files define object identity, callback order and readable carriers.
HOST_FILES = {
    'turn_response_intake.py': 'e93279894afcfbd21a5055c9eb0cf5ab601a34dee1b12e5bf2fc70505f65c61f',
    'turn_truncation.py': 'afeacb0dcf02372882c9e9fda787524b406f241b409e292a0e9fca9b831e5ca0',
    'api_request_hooks.py': '6d320559f3df689cb24a93c9b110124abc7c32f4dcce88ea5aead5f59bdee2a7',
    'transports/types.py': '7d1ecae6c33aaf13b09e3c6c4bb4eba48f385d4c3a45d4da833594056bbd9e58',
    'transports/chat_completions.py': 'd4c5749279b44a33c035b0db1318c8c3c9a5a90a58155285b07b1b39e9133a6d',
}


# Hermes a6a705983d77be85fa50121eb5f7768f4f6c321d
CURRENT_HOST_FILES = {
    **HOST_FILES,
    'turn_response_intake.py': 'b04684a8e5e4840aa5b1182e900069752462712ef21945dc74e41af215110436',
    'turn_truncation.py': '3dc20404409d2c9d3bac449bcdaed56382b3f8a0694222a6fa638c0c4cd6b07a',
    'transports/chat_completions.py': '52d92390a464697be436b65259b250bb34b6944038ea9a0e05ac921432fc92c3',
}


def host_status():
    """Check the installed contract on each load, including profile isolation."""
    try:
        types = import_module('agent.transports.types')
        isolation_mode = import_module('hermes_cli.plugin_isolation').isolation_mode
        if isolation_mode() != 'in_process':
            return 'unsupported_isolation'
        module_file = types.__file__
        if module_file is None:
            return 'unsupported_host'
        root = Path(module_file).resolve().parents[1]
        actual = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in HOST_FILES}
        if actual not in (HOST_FILES, CURRENT_HOST_FILES):
            return 'unsupported_host'
        return 'supported'
    except (ImportError, OSError, ValueError):
        return 'unsupported_host'


@dataclass(frozen=True)
class Outcome:
    status: str
    hits: tuple = ()
    fields: tuple = ()


def _support_status(message, *, support, provider, api_mode, model, base_url):
    """Classify the live carrier independently of inspection and audit decisions."""
    if message is None:
        return 'payload_unavailable'
    if support != 'supported':
        return support
    NormalizedResponse = import_module('agent.transports.types').NormalizedResponse
    if type(message) is not NormalizedResponse:
        return 'unsupported_object'
    provider_data = message.provider_data
    if provider_data is not None and type(provider_data) is not dict:
        return 'unsupported_layout'
    # Unknown carriers may contain alternate copies or required replay material.
    if set(provider_data or {}) - {'reasoning_content', 'refusal'}:
        return 'protected_payload'
    identity = ' '.join(str(value).lower() for value in (provider, model, base_url))
    if (provider != 'openai' or api_mode != 'chat_completions'
            or base_url.rstrip('/') != 'https://api.openai.com/v1'):
        return 'unsupported_provider'
    if any(name in identity for name in ('deepseek', 'kimi', 'moonshot')):
        return 'required_echo'
    return 'supported'


def inspect_reasoning(engine, message, *, mode, support, provider, api_mode, model='', base_url=''):
    """Inspect each readable copy with one ruleset; mutate only a verified plain layout.

    The native stream is asynchronous and may already have delivered deltas. This
    adapter only affects the live candidate used by later persistence and replay.
    """
    status = _support_status(message, support=support, provider=provider, api_mode=api_mode,
                             model=model, base_url=base_url)
    if status != 'supported':
        return Outcome(status)
    pd = message.provider_data or {}
    values = {'reasoning': message.reasoning, 'reasoning_content': pd.get('reasoning_content')}
    if any(value is not None and not isinstance(value, str) for value in values.values()):
        return Outcome('unsupported_layout')
    fields = tuple(name for name, value in values.items() if value)
    if not fields:
        return Outcome('empty')
    hits = []
    try:
        snapshot = engine.snapshot
        for name in fields:
            hits.extend(engine.inspect(values[name], scope=SCOPE, field_path=name, snapshot=snapshot))
    except Exception:
        return Outcome('inspection_failed', fields=fields)
    if not hits:
        return Outcome('clear', fields=fields)
    if mode == 'advisory':
        return Outcome('warned_allowed', tuple(hits), fields)
    # Only built-in dataclass fields/dicts reach this point. Keep the original
    # mapping for rollback if an unexpected mutation/verification failure occurs.
    original_reasoning, original_pd = message.reasoning, message.provider_data
    try:
        replacement = dict(pd)
        replacement.pop('reasoning_content', None)
        message.reasoning = None
        message.provider_data = replacement or None
        if message.reasoning is not None or message.reasoning_content is not None:
            raise ValueError('removal_not_applied')
    except Exception:
        message.reasoning = original_reasoning
        message.provider_data = original_pd
        return Outcome('action_failed', tuple(hits), fields)
    return Outcome('removed', tuple(hits), fields)
