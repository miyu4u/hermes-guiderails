---
title: Files and tool arguments
description: Choose between a complete file and selected fields in a tool call.
---

## How the inspection target is selected

```mermaid
flowchart TD
    A[Tool call] --> B{Rule scope}
    B -->|artifact.text| C[Build proposed file]
    B -->|tool.arguments| D[Select argument values]
    C --> E[Full file text]
    D --> F[Matching string fields]
    E --> G[Run matcher]
    F --> G
    G --> H[Apply profile mode]
```

## Check a proposed file

Use `artifact.text` for supported `write_file`, `edit`, `edit_file` and `patch` operations. Supply an absolute path or a `~/` path. Hermes checks the entire proposed file, across file extensions. Even with `edit_policy: introduced`, an unchanged paragraph containing `[TBD]` can trigger the [first rule](../first-rule/).

## Check only new Notion text

For a Notion MCP server registered as `notion`, save this rule as `patterns/notion.no-tbd.yaml` under the profile’s `guiderails` directory. Match the full tool name registered in Hermes if the server key differs. Run `/guiderails reload` and `/guiderails test notion.no-tbd`.

```yaml
schema_version: 1
rules:
  - id: notion.no-tbd
    revision: 1
    enabled: true
    description: Replace temporary markers before publishing.
    priority: 100
    scopes: [tool.arguments]
    arguments:
      - tool: mcp__notion__notion_update_page
        path: '/content_updates/*/new_str'
    matcher:
      type: match
      value: "[TBD]"
      case_sensitive: true
      normalization: nfc
    edit_policy: whole_result
    announce:
      instruction: Replace the marker with the confirmed date.
    tests:
      positive: ["Release: [TBD]"]
      negative: ["Release: Nov 30"]
```

The wildcard selects each array element. In this argument fragment, the marker in `old_str` locates the sentence. Only `/content_updates/0/new_str` is checked, so this replacement passes.

```json
{"content_updates": [{"old_str": "Release: [TBD]", "new_str": "Release: Nov 30"}]}
```

For page creation, select `/pages/*/content` on `mcp__notion__notion_create_pages`. Argument rules see the submitted payload before execution. Check the resulting page separately.
