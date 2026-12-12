---
title: YAML rule specification
description: Version 1 rule file keys, types, selectors and matching examples.
---

Save each rule file under `<profile-home>/guiderails/patterns/*.yaml`. Run `/guiderails reload` to apply changes. The [v1 schema](https://github.com/miyu4u/hermes-guide-rails/blob/main/src/guiderails/schemas/pattern-set.v1.schema.json) defines the accepted fields.

## Document structure

Provide `schema_version: 1` and a `rules` list of 1–1,000 objects. Use unique string keys and only the fields listed here. The YAML loader accepts at most 32 nested containers and rejects anchors, aliases and explicit tags.

```yaml
schema_version: 1
rules:
  - id: docs.release-date
    revision: 1
    enabled: true
    description: Release notes need a date.
    priority: 80
    scopes: [artifact.text]
    matcher:
      type: regex
      pattern: '^Release: +TBD$'
      flags: [MULTILINE, IGNORECASE]
      normalization: nfc
    edit_policy: whole_result
    announce:
      instruction: Replace TBD with the confirmed release date.
    tests:
      positive: ['Release: tbd']
      negative: ['Release: Nov 30']
```

## Required rule fields

| Key | Type and constraints |
| --- | --- |
| `id` | Unique string, up to 160 characters. `^[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*$` |
| `revision` | Integer ≥ 1. Increment when changing a rule. |
| `enabled` | `true` / `false` |
| `description` | Rule explanation, 1–2,048 characters. |
| `priority` | Integer 0–1,000. Higher values start earlier. The first confirmed violation wins in parallel inspection. |
| `scopes` | Nonempty list of distinct values. `artifact.text`, `tool.arguments`, `assistant.text`, `assistant.reasoning`, `tool.result` |
| `matcher` | One literal or regex object, defined below. |
| `edit_policy` | `introduced` / `whole_result`. Controls comparison in `inspect_edit`. The Hermes file hook checks the whole candidate. |
| `announce.instruction` | Correction for the model, 1–2,048 characters. |
| `tests.positive`, `tests.negative` | Each list contains 1–100 strings of 1–65,536 characters. Positive examples must match; negative ones must pass. |

The schema accepts `tool.result` for standalone use. See [supported features](../support/) for active Hermes hooks and optional assistant scopes.

## matcher

Both forms require `normalization`: `none` keeps the input as supplied; `nfc` applies Unicode NFC.

- `type: match` — Supply `value` (1–4,096 characters) and a boolean `case_sensitive` for substring matching.
- `type: regex` — Supply `pattern` (1–4,096 characters) and `flags`. Choose unique values from `IGNORECASE`, `MULTILINE` and `DOTALL`, or use `[]`.

## Optional fields

- `keep` — Boolean, default `true`. Set `false` to omit a rejected call and result from a supported follow-up request.
- `argument` / `arguments` — Choose one form with `scopes: [tool.arguments]`. The singular form takes one selector and treats `*` literally. The plural form takes a nonempty list of unique selectors; `*` matches one array index.

Each selector requires `tool` (1–256 characters) and `path` (starts with `/`, up to 2,048 characters). Encode a literal `~` as `~0` and a literal `/` within a key as `~1`. [Notion selector example](../tools/)
