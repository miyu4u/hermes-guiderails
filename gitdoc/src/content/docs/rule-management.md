---
title: Propose and approve rules
description: Generate a validated Guiderails rule draft, review its digest, and activate it through the Hermes user command.
---

Guiderails can turn a natural-language request into an inactive rule draft using the configured Hermes model. The draft must pass the rule loader and its positive and negative matcher examples.

## Create a draft

In your test profile, issue a Hermes command:

```text
/guiderails propose Detect [TBD] in proposed file contents and ask for the confirmed release date.
```

The result includes a draft ID, digest, rule document, warnings, and an approval command. Drafts are stored under `<profile-home>/guiderails/drafts/`. Creating a draft does not activate its rules.

## Review and approve

1. Read the rule ID, scopes, matcher, instruction, and test cases in the returned document.
2. Confirm that the positive and negative cases reflect the intended behavior. Inspect any warnings and reject overbroad matches by leaving the draft inactive.
3. When satisfied, enter the returned approval command in Hermes with the exact draft ID and digest:

```text
/guiderails approve <draft_id> <digest>
```

The manager verifies the digest, reconciles managed rules, and applies the approved rules. The model-facing management tool cannot perform approval or reload; those require the user command.

## Verify the active rule

```text
/guiderails list
/guiderails test <rule_id>
/guiderails status
```

Use the actual ID from the draft. Test a matching and a corrected call in a fresh session, then read back the result and inspect the audit report. For manual rule files, use the [first-rule guide](../first-rule/) and [YAML specification](../yaml-spec/).

[Profile behavior](../configuration/) · [Troubleshooting](../operations/)
