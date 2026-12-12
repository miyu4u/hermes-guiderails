---
title: Inspection lifecycle
description: Follow one tool call from the pre-execution hook to the next model request.
---

Suppose the model edits a heading in a release note. The last line still reads `Release: [TBD]`. With [`docs.no-tbd`](../first-rule/) active, why might a heading change trigger a correction?

## How a matching call is handled

```mermaid
flowchart TD
    A[Tool call] --> B[Inspect candidate]
    B --> C{Rule match?}
    C -->|No| D[Run tool]
    C -->|Yes| E{Mode}
    E -->|observe| F[Record and run]
    E -->|strict| G{Rejections left?}
    G -->|No| H[Warn and run]
    G -->|Yes| I[Block call]
    I --> J[Guide next request]
```

## 1. Build the candidate

Hermes calls `pre_tool_call` before dispatching the edit. For a supported exact replacement, Guiderails applies the proposed change in memory and checks the resulting text with `artifact.text`. The last line is part of that candidate. A remote edit uses the fields selected by a `tool.arguments` rule instead.

## 2. Decide whether to run the tool

Higher `priority` values put rules earlier in the inspection order. When rules run concurrently, the first confirmed violation determines the decision. To investigate a specific rule independently, run `/guiderails test docs.no-tbd`.

- In `strict` with rejections left, Hermes skips this edit. The original heading and the last line remain on disk.
- In `observe`, the match is recorded and the tool can apply the heading change. A strict session that has used its allowance for this rule issues a warning and lets the call proceed.

## 3. Send a correction

After a block, request middleware attaches the rule’s instruction to the next eligible model request in a `<guiderails>` block. The model can retry the edit or continue independent reads. A successful read from the same batch stays available.

## 4. Verify the result

Once the release date is confirmed, request both changes in one edit. Read the saved heading and date together. Use `/guiderails report` to compare the initial decision with the file contents.

[Inspect session history](../operations/)
