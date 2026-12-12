---
title: Profile settings
description: Set inspection modes, rejection counts and audit options.
---

This example selects settings for `<profile-home>/guiderails/config.yaml`. A configuration file requires `schema_version: 1`. Start a fresh session after editing it.

```yaml
schema_version: 1
mode: strict
effect_policy: pattern
max_rejections: 3
response:
  enabled: false
reasoning:
  enabled: false
  mode: advisory
logging:
  excerpts: false
  max_outbox: 10000
```

## What happens on a match?

- **strict** — For a session with an ID, matching calls block up to the configured per-rule rejection limit. In the example above, the fourth and later matches warn and proceed. Set `max_rejections: 0` to warn from the first match. Without a session ID, a positive limit can block each match.
- **observe** — Record a match and continue the call. In either mode, malformed payloads, ambiguous edits and effect policy refusals can stop execution.

## What reaches the model?

The rule field `keep: true` retains a rejected call and its failure result. With `keep: false` and identifiable calls in a supported request, the next request omits that pair and keeps the correction and successful sibling results.

## Inspection limits

Candidate size, rule count, regex time and total inspection time are bounded by the configured limits. The generated configuration reference lists their current defaults. If a limit is reached before a violation is confirmed, the call proceeds and Guiderails attempts a `BYPASSED` notice. Inspection or decision-storage errors also let the call proceed.

[Full profile contract](https://github.com/miyu4u/hermes-guiderails/blob/main/docs/CONTRACT.md) · [Rule schema](https://github.com/miyu4u/hermes-guiderails/blob/main/src/guiderails/schemas/pattern-set.v1.schema.json)

For all defaults and accepted values, see the runtime-generated [configuration reference](../config-spec/).
