"""Plain Codex replay pruning at the native, pre-persistence response intake."""

from importlib import import_module

RESPONSE_SCOPE = 'assistant.text'
STRICT_NOTICE = 'This reply was withheld because it violated a Guiderails rule.'

# Only the plain message shape emitted by the verified native Codex adapter.
MESSAGE_FIELDS = {'type', 'role', 'id', 'status', 'phase', 'content', '_codex_output_index'}
PART_FIELDS = {'type', 'text', 'annotations'}
FINAL_PHASES = (None, 'final', 'final_answer')
MESSAGE_PHASES = (*FINAL_PHASES, 'analysis', 'commentary')


def visible_response_text(text):
    """Mirror the verified host's final strip-think + whitespace normalization."""
    scrubber = import_module('agent.agent_runtime_helpers').strip_think_blocks
    return scrubber(None, text).strip()


def _plain_message(item):
    """Accept only the mutable native message and plaintext part shapes."""
    if (type(item) is not dict or set(item) - MESSAGE_FIELDS
            or item.get('type') != 'message' or item.get('role') != 'assistant'
            or type(item.get('content')) is not list):
        return False
    return all(type(part) is dict and not set(part) - PART_FIELDS
               and part.get('type') == 'output_text' and type(part.get('text')) is str
               for part in item['content']) and item.get('phase') in MESSAGE_PHASES


def prune_codex_messages(message, *, api_mode, engine, snapshot):
    """Remove final-candidate plaintext, never tool calls or signed/opaque reasoning.

    The caller has already matched the assembled final candidate. Validate every
    item before replacing the list so an unknown/immutable shape is not half-pruned.
    """
    if api_mode != 'codex_responses':
        return 'unsupported', 0
    normalized_response = import_module('agent.transports.types').NormalizedResponse
    if type(message) is not normalized_response:
        return 'unsupported', 0
    data = message.provider_data
    if data is None:
        return 'not_present', 0
    if type(data) is not dict:
        return 'unsupported', 0
    items = data.get('codex_message_items')
    if items is None:
        return 'not_present', 0
    if type(items) is not list:
        return 'unsupported', 0
    retained = []
    for item in items:
        if not _plain_message(item):
            return 'unsupported', 0
        if item.get('phase') == 'analysis':
            retained.append(item)
            continue
        # Multiple final message items can jointly form a violation. Remove the
        # entire final candidate, not just a matching delta/part within it.
        if item.get('phase') in FINAL_PHASES or engine.inspect(
                ''.join(part['text'] for part in item['content']),
                scope=RESPONSE_SCOPE, snapshot=snapshot, first=True):
            continue
        retained.append(item)
    removed = len(items) - len(retained)
    if removed:
        data['codex_message_items'] = retained
    return ('removed' if removed else 'not_present'), removed
