---
title: Replies and reasoning
description: Enable optional output checks for a Hermes profile.
---

Both output checks start disabled. Add the following keys to the profile configuration, then restart Hermes.

```yaml
schema_version: 1
response: {enabled: true, mode: observe}
reasoning: {enabled: true, mode: advisory}
```

In `docs.no-tbd`, set `scopes: [artifact.text, assistant.text, assistant.reasoning]` and increment `revision`. Keep rules with `arguments` selectors under separate tool-only IDs.

## Output inspection flow

Each enabled scope checks its own candidate. The branches below show the action after a match.

```mermaid
flowchart TD
    A[Matching output] --> B{Scope}
    B -->|assistant.text| C{Reply mode}
    B -->|assistant.reasoning| D{Reasoning mode}
    C -->|observe| E[Append warning]
    C -->|strict| F[Replace reply]
    D -->|advisory| G[Log warning]
    D -->|strict| H[Remove plaintext]
```

## Final reply

Ask Hermes to include `[TBD]` in the final reply. In `observe` the reply ends with a warning naming the rule. In `strict` a matching reply is replaced by the following notice. If you omit `response.mode`, the profile mode applies. Reply matches consume zero tool rejections.

> This reply was withheld because it violated a Guiderails rule.

On the verified native Codex Responses path, the plugin also attempts to remove matching final plain message items from replay. The audit records that outcome separately. Already streamed text stays visible. [Response contract](https://github.com/miyu4u/hermes-guide-rails/blob/main/docs/RESPONSES.md)

## Plaintext reasoning

The supported path is in-process OpenAI Chat Completions on the verified Hermes build. `advisory` preserves text and records the rule ID. `strict` removes matching plaintext candidates. Codex and signed or opaque data fall outside this path. [Reasoning contract](https://github.com/miyu4u/hermes-guide-rails/blob/main/docs/REASONING.md)
