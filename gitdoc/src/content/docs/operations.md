---
title: Session troubleshooting
description: Inspect active rules, read audit events and remove the plugin.
---

## Find an active rule

```text
/guiderails status
/guiderails list
/guiderails reload
/guiderails test docs.no-tbd
```

If the rule is missing, compare the active profile home with the location of `guiderails/patterns/`. Check for duplicate IDs and failing examples. Reload reads rule files. Changes to `config.yaml` take effect in a new plugin runtime.

## Explain a decision

```text
/guiderails stats
/guiderails report
```

- `BLOCKED` — Check the rule ID and the complete proposed file, including unchanged lines.
- `WARNED` — Check the rule’s session count against `max_rejections`.
- `BYPASSED` — Check the candidate size and inspection limits.

Concurrent inspection uses the first confirmed violation. SQLite stores the detection and decision together. The outbox retains failed exports until the count or byte limit requires eviction. A background worker retries in insertion order. Check `/guiderails status` for pending events. Notice visibility depends on the Hermes client.

## Remove the test installation

Exit Hermes and run these commands in your shell. Start a new session to check the result. Profile settings, rules and history live separately in `<profile-home>/guiderails/`.

```sh
profile=guiderails-test
hermes --profile "$profile" plugins disable guiderails
hermes --profile "$profile" plugins remove guiderails
hermes --profile "$profile" plugins list --user
```

For the rule proposal and approval workflow, see [rule management](../rule-management/).
