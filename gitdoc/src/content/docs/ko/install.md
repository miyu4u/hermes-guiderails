---
title: Guiderails 설치
description: Linux와 macOS에서 새 Hermes 프로필에 특정 리비전을 설치합니다.
---

Linux 또는 macOS에 [Hermes Agent](https://github.com/NousResearch/hermes-agent)와 Git을 설치하고 모델을 설정하세요. 셸 변수를 이어서 쓰도록 같은 터미널에서 명령을 실행하세요.

## 테스트 프로필 만들기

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

출력한 디렉터리가 테스트 프로필 경로인지 확인하세요. 기존 프로필은 생성 단계를 건너뛰고 다음 명령으로 설치 목록을 확인하세요: `hermes --profile "$profile" plugins list --user`.

## 설치 및 리비전 확인

```sh
hermes --profile "$profile" plugins install "file://$checkout" \
  --ref "$revision" --enable --yes-deps
hermes --profile "$profile" plugins list --user --enabled --json
hermes --profile "$profile" plugins doctor guiderails --ci
```

활성 목록에서 `guiderails`를 찾고 `git pinned@` 뒤의 값이 `$revision`의 앞부분과 일치하는지 확인하세요. doctor 출력에서 훅 등록을 확인하세요. `regex`, `PyYAML`, `jsonschema`가 누락되면 다음 명령으로 실행 환경을 확인하세요: `hermes --profile "$profile" pm status`.

## 규칙 디렉터리 준비

```sh
mkdir -p "$profile_home/guiderails/patterns"
cp -n examples/config.yaml "$profile_home/guiderails/config.yaml"
```

기존 파일이 있으면 복사를 건너뜁니다. 필요한 설정을 키별로 병합하세요. 설정 파일을 변경하면 Hermes 세션을 새로 여세요. 다음 단계: [첫 규칙 작성](../first-rule/).

## 기존 설정 파일 사용 시

저장소의 `examples/config.yaml`은 응답 검사 모드를 명시적으로 `observe`로 지정합니다. 런타임 기본값에서는 `response.mode`를 생략하면 프로필 모드를 상속합니다. [설정 명세](../config-spec/)를 기준으로 필요한 항목을 병합하세요.
