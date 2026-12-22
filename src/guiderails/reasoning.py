"""Capability checks and live response handling for opt-in reasoning inspection."""
from dataclasses import dataclass
from importlib import import_module

SCOPE = 'assistant.reasoning'


def host_status():
    """Check live response carriers and profile isolation on each load."""
    try:
        types = import_module('agent.transports.types')
        isolation_mode = import_module('hermes_cli.plugin_isolation').isolation_mode
        if isolation_mode() != 'in_process':
            return 'unsupported_isolation'
        response = types.NormalizedResponse('probe content', [], 'stop',
                                            reasoning='probe reasoning',
                                            provider_data={'reasoning_content': 'probe reasoning content'})
        if response.reasoning != 'probe reasoning' or response.reasoning_content != 'probe reasoning content':
            return 'unsupported_host'
        response.reasoning = None
        response.provider_data = None
        if response.reasoning is not None or response.reasoning_content is not None:
            return 'unsupported_host'
        if response.content != 'probe content':
            return 'unsupported_host'
        return 'supported'
    except Exception:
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
