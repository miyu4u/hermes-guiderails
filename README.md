# Guiderails for Hermes Agent

[Korean README](README.ko.md) · [Documentation](https://miyu4u.github.io/hermes-guiderails/) · [Korean documentation](https://miyu4u.github.io/hermes-guiderails/ko/)

## Introduction

Guiderails is a Hermes Agent plugin that checks tool calls before execution. It applies profile-specific rules to tool arguments and proposed local file contents, then sends any correction specified by the rule in a `<guiderails>` block in the next model request.

## Problem and use cases

Guiderails was designed to address the “white bear effect”: a model can write a phrase in a file or Notion page even after being instructed to avoid it. A model can similarly use `console.log(...)` where a project requires a shared logger. Guiderails detects these patterns in the tool call and tells the model what to change before the content is saved.

These examples assume the relevant rule is active and has rejections remaining in `strict` mode. Each `<guiderails>` block shows the correction sent in the next model request after a blocked call. The model decides whether to revise and retry the call. The guidance from the Korean example rules is translated here for clarity.

### Example 1: Replace a vague deadline in a file

When you edit a task document, the [`ko.avoid-vague-timing`](examples/patterns/ko.avoid-vague-timing.yaml) rule uses `artifact.text` to inspect the entire file as it would appear after the edit. The rule matches `가능한 한 빨리` (“as soon as possible”), including any existing sentence the edit leaves unchanged.

```text
<guiderails>
Guiderails correction (ko.avoid-vague-timing): The call was blocked because it violated a rule.
Rule: “As soon as possible” leaves the deadline unclear.
How to fix it: Give a confirmed deadline, such as “Handle this by Friday at 17:00.” If the deadline is unknown, say so explicitly.
Submit the corrected call in the same turn or continue with independent read operations.
</guiderails>
```

If the deadline is known, replace `가능한 한 빨리 처리한다.` (“Handle this as soon as possible.”) with `금요일 17시까지 처리한다.` (“Handle this by Friday at 17:00.”). If you cannot confirm a deadline, write `처리 기한은 미정입니다.` (“The deadline has yet to be determined.”).

### Example 2: Correct text before writing to Notion

Apply the [`ko.avoid-meaning-disclaimer`](examples/patterns/ko.avoid-meaning-disclaimer.yaml) rule to Notion MCP calls. It checks text destined for the page, including `/pages/*/content` on page creation and `/new_str` or `/content_updates/*/new_str` on partial edits. This example uses `content_updates` to replace an existing sentence.

```mermaid
flowchart LR
    Edit["Request a partial Notion edit"] --> New["Guiderails checks new_str"]
    New -->|Passes rule| Old["Notion tool finds the target using old_str"]
    Old --> Update["Replace the matching sentence with new_str"]
    New -->|Violates rule| Guide["Block the call and provide correction guidance"]
```

```text
<guiderails>
Guiderails correction (ko.avoid-meaning-disclaimer): The call was blocked because it violated a rule.
Rule: Avoid statements that undercut the preceding sentence, such as “The review is complete. This does not imply formal approval.”
How to fix it: State what you mean directly, without adding a qualification or disclaimer afterward.
Submit the corrected call in the same turn or continue with independent read operations.
</guiderails>
```

### Example 3: Use the project's shared logger

If a TypeScript project uses a shared logging module, add a custom `artifact.text` rule that matches `console.log(...)`. In the correction guidance, name the project logger and explain how to use it.

```mermaid
flowchart LR
    Write["Request a TypeScript file write"] --> Check["Check proposed file contents for console.log"]
    Check -->|Violates rule| Guide["Suggest the project logger"]
    Guide --> Rewrite["Switch to the project logger"]
    Rewrite --> Write
    Check -->|Passes rule| Save["Write the file"]
```

A custom rule with the ID `ts.use-project-logger` could send this guidance:

```text
<guiderails>
Guiderails correction (ts.use-project-logger): The call was blocked because it violated a rule.
Rule: TypeScript code in this project must use the shared logger.
How to fix it: Replace console.log(...) with logger.info(...) and import logger from the project's logging module if needed.
Submit the corrected call in the same turn or continue with independent read operations.
</guiderails>
```

For example, replace `console.log('Sync complete')` with `logger.info('Sync complete')`, add the required import, and retry the call. The pattern may also match strings or comments, so check the rule against real code and exceptions before activating it.

## Core features

### Inspection targets and rule management

- `artifact.text` inspects supported file candidates. Use absolute or `~/` paths for local writes and edits.
- `tool.arguments` inspects the arguments passed to a tool. For remote tools and tools that produce dynamic output, write rules against the arguments Hermes receives before execution. An `arguments` list can select tool names and paths such as `/pages/*/content`; audit entries record concrete paths such as `/pages/1/content`.
- `/guiderails propose <request>` creates an inactive rule draft. Review it, then use `/guiderails approve <draft_id> <digest>` to activate it.

### Final reply inspection

Final reply inspection is off by default. To enable it, set `response: {enabled: true, mode: observe}` in the profile and add `assistant.text` to the rule's `scopes`. Rules with argument selectors apply only to tools. If you omit `response.mode`, it inherits the profile's `mode`. Set `response.mode` to `observe` to show warnings on replies while keeping tools in `strict` mode.

- Advisory (`observe`) streams the original text and appends a warning with the rule ID. Strict (`strict`) requests held delivery and replaces a matching final reply with `This reply was withheld because it violated a Guiderails rule.` Neither mode charges a tool rejection or stores reply excerpts. Inspection or decision-storage failure leaves the reply unchanged.
- On the verified native Codex Responses path, strict intake also removes the final candidate's plain `codex_message_items` before persistence. It preserves tool calls/results and signed/opaque reasoning. Unsupported or failed pruning is recorded separately from the final-body replacement; this is not a general provider-data deletion guarantee.
- Audit records include the `assistant.text` scope, the rule ID, the action taken on the reply, and the separate pruning result. The pruning result describes the change to the local response object. To verify that the change persisted, check the returned reply, reopen the SQLite record, and inspect the next model request. If the native hook times out, it may finish after Hermes has saved the reply.

### Blocking and correction guidance

- In `strict` mode, each rule can reject up to `max_rejections` matching calls per session (default: 3). After the limit is reached, matching calls proceed with a warning. Set `max_rejections` to `0` to warn from the first match.
- In `observe` mode, Guiderails records rule matches and lets the call proceed. Either mode can block malformed calls or calls denied by the configured effect policy.
- With the default `keep: true`, rejected calls retain their failure result. With `keep: false`, the next model request omits the rejected call and its result while retaining the other calls in the batch and the correction guidance.

### Notifications and audit records

A call blocked in `strict` mode can produce a `Guiderails · BLOCKED · <tool> · <event prefix>` notice. The first warning for a call uses `WARNED`. Supported Ink sessions display the notice during the turn. Messaging platforms receive it through Hermes' public `post_message` API.

Guiderails saves detections and decisions to SQLite immediately. A background worker writes events to JSONL in the order they were saved and retries failed exports automatically. Run `/guiderails status` to see how many events are pending.

Each profile retains up to `logging.max_outbox` events (default: 10,000) or `logging.max_audit_bytes` of JSON payloads (default: 64 MiB), whichever limit it reaches first. To make room, Guiderails deletes the oldest exported records first. If it still needs space, it deletes the oldest pending records. `audit_usage.evicted_pending` counts records deleted before Guiderails marked their export as complete.

## Installation

Use Linux or macOS with [Hermes Agent](https://github.com/NousResearch/hermes-agent) installed. See the [verified native output environment](docs/verified-output-environment.json) and [validation procedure](docs/VALIDATION.md) for the tested Hermes revision and Python version. The Hermes plugin ID is `guiderails`.

**Copyable agent handoff**

```text
Install Guiderails into my local Hermes profile <profile>. Clone https://github.com/miyu4u/hermes-guiderails.git, inspect plugin.yaml, __init__.py and src/guiderails, and record the reviewed HEAD. Use hermes --version and hermes --profile <profile> config path to confirm the runtime and profile home. Follow this README to install from that local checkout at the reviewed SHA. Report the profile path, installed revision, activation, and dependency/load check. Preserve existing profile configuration and rules. Use the examples in a test profile.
```

Clone and review the committed files.

```sh
git clone https://github.com/miyu4u/hermes-guiderails.git
cd hermes-guiderails
checkout=$(pwd -P)
revision=$(git rev-parse HEAD)
git show --stat "$revision"
```

Choose an existing profile, or create a disposable one with `hermes profile create guiderails-test`. Run the following from the inspected clone, setting `profile` to the intended name:

```sh
profile=guiderails-test
hermes --version
config_path=$(hermes --profile "$profile" config path)
printf 'Profile config: %s\n' "$config_path"
```

Confirm the printed path belongs to the intended profile. Its directory is the profile home. Check for an existing `guiderails` entry with `hermes --profile "$profile" plugins list --user` before installing. This command installs the reviewed Git commit from the local clone, enables it, and consents to the manifest's Python requirements (`regex`, `PyYAML`, and `jsonschema`) in Hermes's environment:

```sh
hermes --profile "$profile" plugins install "file://$checkout" \
  --ref "$revision" --enable --yes-deps
hermes --profile "$profile" plugins list --user --enabled --json
hermes --profile "$profile" plugins doctor guiderails --ci
```

Confirm that `guiderails` appears as `enabled`, its `git pinned@…` source matches the prefix of `$revision`, and `doctor` loads the plugin and reports its registrations. This exercises the Hermes runtime that imports the declared dependencies. If a dependency is missing, inspect `hermes --profile "$profile" pm status` and resolve the reported environment issue before proceeding. Reopen any running Hermes session for that profile after installation.

### Optional SQLite cleanup after upgrading

Guiderails creates new databases with `auto_vacuum=INCREMENTAL` and preserves the existing mode on upgrade. SQLite reuses pages freed by deletions for future writes. Guiderails does not run vacuum commands.

Use this procedure only if `guiderails/state.sqlite3` is unusually large and you need to reclaim disk space. First, confirm that `/guiderails status` shows `outbox_count` as zero. Stop Hermes and the Gateway for that profile, then back up the database. You may need up to twice the database size in additional free space.

```sh
db='/path/to/profile/guiderails/state.sqlite3'
test -f "$db" && sqlite3 -bail "$db" 'VACUUM; PRAGMA quick_check;'
```

Substitute the actual path and verify that the result is `ok`. To also switch the existing database to `INCREMENTAL`, replace the SQL above with `PRAGMA auto_vacuum=INCREMENTAL; VACUUM; PRAGMA quick_check;`.

## Configure and verify

### Apply settings and rules to a profile

Copy [examples/config.yaml](examples/config.yaml) to `<profile-home>/guiderails/config.yaml` and the desired [example rule files](examples/README.md) to `<profile-home>/guiderails/patterns/`. Create the directories if needed. Merge settings and rules into an existing profile by key and rule ID. Configuration changes require a fresh plugin runtime; `/guiderails reload` refreshes rule files.

The [v1 JSON schema](src/guiderails/schemas/pattern-set.v1.schema.json) defines the rule file format. The minimum value for `logging.max_outbox` is 2.

Set `limits.max_document_bytes` to limit the combined size of rule files and the size of each draft (default: 1 MiB). `logging.max_database_bytes` limits growth of the main SQLite file (default: 512 MiB), rounded down to whole pages. Lowering it does not shrink an existing file. Leave room for indexes and other data beyond `logging.max_audit_bytes`.

### Verify blocking and correction

1. Start `hermes --profile "$profile"`. Run `/guiderails status`, `/guiderails list`, and `/guiderails test ko.avoid-vague-timing` to check the plugin and the example rule.
2. In a fresh `strict` session with a model configured, ask Hermes to use `write_file` to save `가능한 한 빨리 처리한다.` at a new, writable absolute path under a temporary directory. Confirm that Guiderails blocks the call and shows correction guidance.
3. Ask Hermes to save `금요일 17시까지 처리한다.` at the same path and verify the file contents. Use `/guiderails stats` and `/guiderails report` to view detection history.

## Removal and limitations

### Remove the plugin and profile data

```sh
hermes --profile "$profile" plugins disable guiderails
hermes --profile "$profile" plugins remove guiderails
hermes --profile "$profile" plugins list --user
```

Start a new Hermes session to verify that the plugin is gone. To remove its profile data too, back up anything you want to keep and delete `<profile-home>/guiderails/`. That directory holds settings, rules, drafts, SQLite state, and audit history.

### Operational limitations

> **Caution:** Avoid setting `max_rejections` so high that the limit is effectively unlimited. The model may repeatedly retry a blocked call or try unexpected ways to complete the task. If you see this behavior, use a different way to guide the model.

- **Review before use:** Guiderails is experimental. Review it before use. If an agent handles installation, it must ask whether you want to review the plugin before it installs it.
- **Inspection and failure behavior:** Guiderails helps the model correct its tool use. Hermes and the target system enforce access permissions. If inspection reaches a resource limit before confirming a violation, Hermes may run the call and show `Guiderails · BYPASSED · Inspection budget exceeded`. If an error prevents inspection or decision storage, Hermes continues handling the call. If Guiderails cannot attach correction guidance, Hermes continues with the original model request.
- **Notification support:** Testing has focused on the TUI, which uses an undocumented Hermes API for notifications as of v23.4. You can see Guiderails activity in the status bar. More visible notifications require upstream API support. Notification visibility in messaging platforms and web apps depends on each client's `post_message` implementation.
- **Notification delivery:** Guiderails attempts delivery once per event. Discord history backfill may treat notices as chat messages. Set `logging.level: DEBUG` in the Hermes profile to see delivery failures in `logs/agent.log`.

## Inspiration

This project was inspired by omp's [ttsr](https://omp.sh/docs/ttsr). It's a great feature.

## License

[MIT](LICENSE)

## Reasoning

Reasoning inspection is off by default. See [Reasoning inspection and support matrix](docs/REASONING.md) for how Guiderails checks reasoning accessors on a live response object, removes plaintext from response candidates, and handles content that has already streamed.
