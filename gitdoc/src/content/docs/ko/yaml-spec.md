---
title: YAML 규칙 스펙
description: v1 규칙 파일의 키와 자료형, 선택자, 매칭 예제를 설명합니다.
---

규칙 파일은 `<profile-home>/guiderails/patterns/*.yaml`에 저장합니다. `/guiderails reload`로 변경을 적용하세요. [v1 스키마](https://github.com/miyu4u/hermes-guide-rails/blob/main/src/guiderails/schemas/pattern-set.v1.schema.json)에서 필드 정의를 확인할 수 있습니다.

## 문서 구조

`schema_version: 1`과 규칙 객체 1~1,000개를 담은 `rules` 목록이 필요합니다. 키는 중복 없는 문자열로, 여기에 명시한 필드만 사용합니다. YAML 로더는 중첩 깊이 32까지 허용하고 앵커, 별칭, 명시적 태그를 거절합니다.

```yaml
schema_version: 1
rules:
  - id: docs.release-date
    revision: 1
    enabled: true
    description: 배포 공지에는 날짜가 필요합니다.
    priority: 80
    scopes: [artifact.text]
    matcher:
      type: regex
      pattern: '^Release: +TBD$'
      flags: [MULTILINE, IGNORECASE]
      normalization: nfc
    edit_policy: whole_result
    announce:
      instruction: TBD를 확정된 배포일로 바꾸세요.
    tests:
      positive: ['Release: tbd']
      negative: ['Release: Nov 30']
```

## 규칙의 필수 필드

| 키 | 자료형과 조건 |
| --- | --- |
| `id` | 고유 문자열, 최대 160자. `^[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*$` |
| `revision` | 1 이상 정수. 규칙을 수정할 때 올립니다. |
| `enabled` | `true` / `false` |
| `description` | 규칙 설명, 1~2,048자. |
| `priority` | 정수 0~1,000. 큰 값부터 검사를 시작하며 병렬 검사에서는 먼저 확인한 위반으로 판정합니다. |
| `scopes` | 중복 없이 하나 이상 지정합니다. `artifact.text`, `tool.arguments`, `assistant.text`, `assistant.reasoning`, `tool.result` |
| `matcher` | 아래 문자열 또는 정규식 객체 중 하나입니다. |
| `edit_policy` | `introduced` / `whole_result`. `inspect_edit`의 비교 방식입니다. Hermes 파일 훅은 편집 후 전체를 검사합니다. |
| `announce.instruction` | 모델에 전달할 교정 방법, 1~2,048자. |
| `tests.positive`, `tests.negative` | 각 목록에 1~65,536자 문자열을 1~100개 넣습니다. 양성은 일치하고 음성은 통과해야 합니다. |

`tool.result`는 스키마에서 허용하는 독립 검사 범위입니다. Hermes가 실제 검사하는 대상과 응답 검사 설정은 [지원 범위](../support/)에서 확인하세요.

## matcher

두 형식 모두 `normalization`이 필수입니다. `none`은 입력 그대로, `nfc`는 유니코드 NFC로 정규화해 검사합니다.

- `type: match` — `value`(1~4,096자)와 대소문자 구분 여부인 `case_sensitive`(불리언)를 지정해 부분 문자열을 찾습니다.
- `type: regex` — `pattern`(1~4,096자)과 `flags`를 지정합니다. `IGNORECASE`, `MULTILINE`, `DOTALL`을 중복 없이 선택하거나 빈 목록 `[]`을 사용하세요.

## 선택 필드

- `keep` — 불리언, 기본값 `true`. `false`로 설정하면 지원하는 후속 요청에서 거절된 호출과 결과 쌍을 제외합니다.
- `argument` / `arguments` — `scopes: [tool.arguments]`에서 둘 중 하나를 사용합니다. 단수형은 선택자 한 개를 받고 `*`를 문자 그대로 처리합니다. 복수형은 중복 없는 선택자 하나 이상을 목록으로 받으며 `*`가 배열 인덱스 하나와 일치합니다.

선택자마다 `tool`(1~256자)과 `path`(`/`로 시작, 최대 2,048자)가 필요합니다. 키에 포함된 `~`는 `~0`, `/`는 `~1`로 씁니다. [Notion 선택자 예제](../tools/)
