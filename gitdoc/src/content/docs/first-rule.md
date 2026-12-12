---
title: Write your first rule
description: Detect a temporary release date and test a corrected write.
---

Use the test profile from [installation](../install/). In a fresh `strict` session, this rule catches the literal text `[TBD]` before Hermes saves a file.

## Save the YAML

Save this file as `$profile_home/guiderails/patterns/docs.no-tbd.yaml`.

```yaml
schema_version: 1
rules:
  - id: docs.no-tbd
    revision: 1
    enabled: true
    description: Replace temporary markers before publishing.
    priority: 100
    scopes: [artifact.text]
    matcher:
      type: match
      value: "[TBD]"
      case_sensitive: true
      normalization: nfc
    edit_policy: whole_result
    announce:
      instruction: Replace the marker with the confirmed date. Ask the user if the date is unknown.
    tests:
      positive: ["Release: [TBD]"]
      negative: ["Release: Nov 30"]
```

## Run the examples

```sh
hermes --profile "$profile"
```

Enter these commands individually in Hermes. A positive case must match and a negative case must pass.

```text
/guiderails reload
/guiderails list
/guiderails test docs.no-tbd
```

## Follow a write through Hermes

1. Ask the model to call `write_file` with `Release: [TBD]` at a new absolute path in a temporary directory.
2. The `pre_tool_call` hook checks the proposed file. With rejections left, Hermes skips the write and the next eligible model request receives the rule instruction inside `<guiderails>`. The model chooses whether to retry.
3. Confirm November 30 as the date and ask for `Release: Nov 30` at the same path. Read back the file and run `/guiderails report` to locate the first decision.

## Revise a rule

Keep the ID unique across files and increment `revision` on changes. `match` searches for a substring. For `regex` use `pattern` and `flags` (for example `[IGNORECASE]`) in place of `value` and `case_sensitive`. Both accept `normalization: none` or `nfc`. Run reload and test again.

## Verify the result

Use a new file path for the first request. Compare the `BLOCKED` event, absence of the target file, and correction on the next eligible request. The second request should create the file with exactly `Release: Nov 30`. If the model does not call the named tool or targets another file, repeat the step with the tool and path explicitly specified. November 30 is the date explicitly confirmed by the user in the second request.

[Rule drafting and approval](../rule-management/) · [Real use cases](../use-cases/)
