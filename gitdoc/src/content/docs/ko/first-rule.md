---
title: 첫 규칙 작성
description: 임시 배포 일정을 감지하고 수정된 파일 쓰기를 확인합니다.
---

[설치](../install/) 단계에서 만든 테스트 프로필을 사용합니다. 새 `strict` 세션에서 Hermes가 파일을 저장하기 전에 `[TBD]` 문자열을 찾는 규칙입니다.

## YAML 저장

저장 경로: `$profile_home/guiderails/patterns/docs.no-tbd.yaml`.

```yaml
schema_version: 1
rules:
  - id: docs.no-tbd
    revision: 1
    enabled: true
    description: 게시 전에 임시 표식을 교체합니다.
    priority: 100
    scopes: [artifact.text]
    matcher:
      type: match
      value: "[TBD]"
      case_sensitive: true
      normalization: nfc
    edit_policy: whole_result
    announce:
      instruction: 임시 표식을 확인된 날짜로 교체하세요. 날짜가 미확정이면 사용자에게 확인하세요.
    tests:
      positive: ["Release: [TBD]"]
      negative: ["Release: Nov 30"]
```

## 예제 실행

```sh
hermes --profile "$profile"
```

Hermes에서 다음 명령을 한 줄씩 실행하세요. positive 입력은 일치하고 negative 입력은 통과해야 합니다.

```text
/guiderails reload
/guiderails list
/guiderails test docs.no-tbd
```

## 파일 쓰기 과정 확인

1. 모델에 임시 디렉터리의 새 절대 경로를 지정하고 `write_file`로 `Release: [TBD]`를 쓰도록 요청하세요.
2. `pre_tool_call` 훅이 저장할 파일을 검사합니다. 거절 횟수가 남아 있으면 쓰기를 중단하고 다음 모델 요청의 `<guiderails>` 블록에 규칙의 지시문을 담습니다. 재시도 여부는 모델이 결정합니다.
3. 11월 30일로 일정을 확정하고 같은 경로에 `Release: Nov 30`을 쓰도록 요청하세요. 파일을 다시 읽고 `/guiderails report`에서 첫 판정을 확인하세요.

## 규칙 수정

파일 전체에서 고유한 ID를 유지하고 내용을 바꿀 때 `revision`을 올리세요. `match`는 부분 문자열을 찾습니다. `regex`에서는 `value`와 `case_sensitive` 대신 `pattern`과 `flags`(예: `[IGNORECASE]`)를 씁니다. 두 방식 모두 `normalization`에 `none` 또는 `nfc`를 지정합니다. 변경 후 reload와 test를 다시 실행하세요.

## 성공 판정

첫 번째 요청은 새 파일을 대상으로 합니다. `BLOCKED` 기록, 파일 미생성, 다음 모델 요청의 교정 안내를 대조하세요. 두 번째 요청은 파일이 생성되고 내용이 `Release: Nov 30`과 일치해야 합니다. 모델이 도구를 호출하지 않거나 다른 파일을 선택하면 해당 단계의 결과로 판정하지 말고 도구명과 경로를 지정해 재실행하세요. 이 예제의 11월 30일은 사용자가 두 번째 요청에서 명시적으로 확정한 값입니다.

[규칙 초안과 승인](../rule-management/) · [실제 활용 사례](../use-cases/)
