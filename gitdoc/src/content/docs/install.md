---
title: Install Guiderails
description: Install a pinned revision in a new Hermes profile on Linux or macOS.
---

Start with [Hermes Agent](https://github.com/NousResearch/hermes-agent), Git and a configured model on Linux or macOS. Run the shell commands in one terminal so the variables carry over.

## Create a test profile

```sh
git clone https://github.com/miyu4u/hermes-guiderails.git
cd hermes-guiderails
checkout=$(pwd -P)
revision=$(git rev-parse HEAD)
git show --stat "$revision"
hermes --version
profile=guiderails-test
hermes profile create "$profile"
config_path=$(hermes --profile "$profile" config path)
profile_home=$(dirname "$config_path")
printf '%s\n' "$profile_home"
```

Check that the printed directory belongs to the test profile. For an existing profile, skip creation and check installed plugins with `hermes --profile "$profile" plugins list --user`.

## Install and check the revision

```sh
hermes --profile "$profile" plugins install "file://$checkout" \
  --ref "$revision" --enable --yes-deps
hermes --profile "$profile" plugins list --user --enabled --json
hermes --profile "$profile" plugins doctor guiderails --ci
```

Find `guiderails` in the enabled list. Compare the `git pinned@` prefix with `$revision` and check that doctor lists the hooks. For missing `regex`, `PyYAML` or `jsonschema`, inspect the environment with `hermes --profile "$profile" pm status`.

## Prepare the rule directory

```sh
mkdir -p "$profile_home/guiderails/patterns"
cp -n examples/config.yaml "$profile_home/guiderails/config.yaml"
```

The copy preserves an existing file. Merge settings by key if needed. Open a new Hermes session after changing configuration. Continue to [your first rule](../first-rule/).

## When using an existing configuration

The repository's `examples/config.yaml` explicitly selects `observe` for response mode. With the runtime defaults, omitting `response.mode` inherits the profile mode. Merge the keys you need using the [configuration reference](../config-spec/).
