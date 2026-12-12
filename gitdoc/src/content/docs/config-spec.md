---
title: Config specification
description: Version 1 config.yaml defaults, limits and template options.
---

`<profile-home>/guiderails/config.yaml` · 64 KiB maximum. The only required key is `schema_version: 1`. An absent file uses defaults. Nested sections merge by key. Start a new Hermes session after changing this file.

## Example profile

Block up to two matching calls per rule and session. Display warnings for matching final replies when a rule includes `assistant.text`.

```yaml
schema_version: 1
mode: strict
max_rejections: 2
response:
  enabled: true
  mode: observe
limits:
  regex_timeout_ms: 20
logging:
  excerpts: false
  max_outbox: 10000
```

## Tools and output

| Key | Default | Accepted values |
| --- | --- | --- |
| `mode` | `strict` | `strict` / `observe` |
| `effect_policy` | `pattern` | `pattern` / `verified` |
| `max_rejections` | 3 | Integer ≥ 0; 0 warns immediately. |
| `response.enabled` | `false` | `true` / `false` |
| `response.mode` | Inherits `mode` | `strict` / `observe` |
| `reasoning.enabled` | `false` | `true` / `false` |
| `reasoning.mode` | `advisory` | `advisory` / `strict` |

Dots indicate nested YAML keys. For example, put `enabled` inside `response`. See [support by operation](../support/) · [profile behavior](../configuration/)

## limits

Sizes and counts are integers. Timeouts accept positive numbers up to 60,000 in the unit named by each key.

| Key | Default | Accepted values |
| --- | --- | --- |
| `max_candidate_bytes` | 1,048,576 | 1–16,777,216 |
| `max_rules` | 1,000 | 1–1,000 |
| `max_pattern_chars` | 4,096 | 1–4,096 |
| `max_hits` | 10,000 | 1–10,000 |
| `regex_timeout_ms` | 20 | (0, 60,000] ms |
| `max_inspection_ms` | 1,000 | (0, 60,000] ms |
| `compile_timeout_seconds` | 2 | (0, 60,000] s |
| `diff_timeout_ms` | 1,000 | (0, 60,000] ms |

## logging

Numeric settings are integers. Rotation uses file size and optionally the UTC day. `max_outbox` bounds pending exports. Excerpts apply to eligible detections; final replies and reasoning use metadata only.

| Key | Default | Accepted values |
| --- | --- | --- |
| `rotate_bytes` | 10,485,760 | 1–1,073,741,824 |
| `rotate_utc_daily` | `true` | `true` / `false` |
| `retention_days` | 30 | 1–3,650 |
| `max_archive_bytes` | 209,715,200 | 1–10,737,418,240 |
| `max_outbox` | 10,000 | 2–1,000,000 |
| `excerpts` | `false` | `true` / `false` |
| `excerpt_chars` | 160 | 1–1,024 |
| `excerpt_retention_days` | 1 | 1–30 |

## guidance_templates

Map message keys to nonempty strings. The default is an empty mapping, which selects built-in text. Include all listed placeholders by name. Escape literal braces as `{{` and `}}`.

- `correction`: `{rule_id}`, `{description}`, `{instruction}`, `{continuation}`
- `warning`: `{rule_id}`, `{description}`, `{instruction}`
- Plain messages: `continuation`, `ambiguous_file_format`, `ambiguous_or_fuzzy_edit`, `inspection_rejection`, `invalid_tool_payload`, `human_approval_required`

Invalid template entries log an error and use their built-in text. Unknown template names are ignored. Unknown keys elsewhere in the config fail validation.

## Schema-only settings

The runtime validates the following values. Use the rule field `keep` for rejected-call history and `max_rejections` for session limits. The model chooses when to retry.

| Key | Default | Accepted values |
| --- | --- | --- |
| `context_mode` | `discard` | `discard` / `keep` |
| `display.on_interrupt` | `mark` | `mark` / `retract` |
| `retry.max_retries` | 3 | Integer 0–100 |
| `retry.max_turn_retries` | 6 | Integer 0–1,000 |
| `retry.max_session_blocks` | 3 | Integer 0–100 |
| `retry.max_elapsed_seconds` | 120 | (0, 86,400] s |
| `semantic.enabled` | `false` | `false` |

[Runtime schema and defaults](https://github.com/miyu4u/hermes-guide-rails/blob/main/src/guiderails/config.py)
