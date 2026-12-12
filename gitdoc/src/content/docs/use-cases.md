---
title: Runtime guardrail use cases
description: Apply Guiderails to document deadlines, Notion MCP update arguments, and TypeScript logging conventions in Hermes Agent.
---

Choose the scope that matches where the unwanted behavior occurs. A rule checks a concrete candidate before a supported call, and the model receives correction guidance when the call is rejected. Test the rule before enabling it in a working profile.

## Documents: replace ambiguous deadlines

Use `artifact.text` for supported local file writes. Detect vague deadlines or placeholders, ask the user for a confirmed date, and retry with that date. A whole-file inspection also sees unchanged lines.

- [First rule: detect a placeholder](../first-rule/)
- [Repository example: vague timing](https://github.com/miyu4u/hermes-guiderails/blob/main/examples/patterns/ko.avoid-vague-timing.yaml)

## Notion: inspect only the submitted content

Use `tool.arguments` to check new text sent to the Notion MCP server. Select `/content_updates/*/new_str` for partial edits, not the old text used to locate the replacement. Verify the resulting page separately.

- [MCP argument selector walkthrough](../tools/)
- [Repository example: disclaimer-like wording](https://github.com/miyu4u/hermes-guiderails/blob/main/examples/patterns/ko.avoid-meaning-disclaimer.yaml)

## TypeScript: enforce a shared logger

A literal matcher can detect `console.log(` in supported local file candidates. This illustrative rule directs the model to use the project's logger.

```yaml
schema_version: 1
rules:
  - id: ts.use-project-logger
    revision: 1
    enabled: true
    description: Use the shared project logger.
    priority: 100
    scopes: [artifact.text]
    matcher:
      type: match
      value: "console.log("
      case_sensitive: true
      normalization: nfc
    edit_policy: whole_result
    announce:
      instruction: Use the shared logger and import it from the project's existing logging module.
    tests:
      positive: ["console.log('ready')"]
      negative: ["logger.info('ready')"]
```

Literal matching also sees comments and strings, and this rule is profile-wide for supported candidates, including non-TypeScript files. Refine your test corpus and scope before enabling it. Pair it with the project's normal lint and test tools.

## How does this compare with system prompts?

A system prompt supplies behavioral instructions before model generation. Guiderails can check the proposed candidate against a concrete rule at runtime and return a correction after a matching call. The two mechanisms can work together. Inspection budgets, unsupported paths, or the rejection limit can allow a call to proceed; consult the [supported operations](../support/) and [profile behavior](../configuration/).

The project is inspired by [OMP TTSR](https://omp.sh/docs/ttsr). Guiderails documents the Hermes-specific hooks, scopes, and management workflow in this site.

[More example rules](https://github.com/miyu4u/hermes-guiderails/tree/main/examples)
