---
title: Supported environments and features
description: Check which Hermes operations, providers and content Guiderails can inspect.
---

## Environment

Install on Linux or macOS with Hermes Agent. The plugin manifest declares `regex`, `PyYAML` and `jsonschema`. For native output features the project tested Hermes [`a428f53`](https://github.com/NousResearch/hermes-agent/commit/a428f5344f777ccafe389c79d5b09384abef1437) with Python 3.14.9. Use `hermes --version` and the [installation checks](../install/) to identify your runtime.

## Tool calls

| Operation | What Guiderails inspects |
| --- | --- |
| `write_file`, `edit`, `edit_file`, `patch` | The entire proposed file for supported writes, exact replacements and v4a patches. Use an absolute path or `~/`. |
| MCP | String values in arguments, optionally selected by tool name and path. Inspect the saved remote result separately. |
| `read_file`, `search_files` | Direct calls receive argument shape and size checks only. |
| Terminal and code execution | `pattern` checks supplied arguments. `verified` rejects terminal, code execution and unverified external effects. |

When the local backend or relative path base cannot be resolved, Hermes continues the call. An ambiguous replacement can stop the edit. Direct edits in other applications are outside the Hermes hook.

## Model output

- `assistant.text` — Enable `response.enabled` for assembled final replies. The verified native Codex Responses path can also remove final plaintext message items from replay. Body replacement and replay removal have separate outcomes.
- `assistant.reasoning` — Enable `reasoning.enabled` for plaintext on the verified in-process OpenAI Chat Completions path. Codex, signed and opaque payloads are excluded.
- Previously streamed text remains visible. Intermediate progress and `tool.result` are outside the native inspection path.

[Tool examples](../tools/) · [Output settings](../responses/)
