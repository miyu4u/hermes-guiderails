---
title: 프로필 설정
description: 검사 모드와 거절 횟수, 감사 설정을 지정합니다.
---

`<profile-home>/guiderails/config.yaml`의 설정 예제입니다. 설정 파일에는 `schema_version: 1`이 필요합니다. 변경 후 새 세션을 시작하세요.

```yaml
schema_version: 1
mode: strict
effect_policy: pattern
max_rejections: 3
response:
  enabled: false
reasoning:
  enabled: false
  mode: advisory
logging:
  excerpts: false
  max_outbox: 10000
```

## 규칙이 일치하면 어떻게 되나요?

- **strict** — 세션 ID가 있으면 설정된 규칙별 거절 한도까지 호출을 차단합니다. 위 예제에서는 네 번째부터 경고 후 진행합니다. `max_rejections: 0`이면 첫 감지부터 경고합니다. 세션 ID가 없고 한도가 양수이면 일치할 때마다 차단될 수 있습니다.
- **observe** — 일치한 기록을 남기고 호출을 진행합니다. 두 모드 모두 잘못된 인자 구조, 모호한 편집, 효과 정책에 따른 거절로 실행이 중단될 수 있습니다.

## 모델에는 무엇이 전달되나요?

규칙의 `keep: true`는 거절된 호출과 실패 결과를 유지합니다. `keep: false`를 쓰면 호출을 식별할 수 있는 지원 형식의 다음 요청에서 해당 쌍을 제외하고 교정 안내와 같은 배치의 성공 결과를 전달합니다.

## 검사 한도

후보 크기, 규칙 개수, 정규식 시간과 전체 검사 시간은 설정된 한도를 따릅니다. 현재 기본값은 자동 생성하는 설정 명세에서 확인하세요. 위반 확인 전에 한도에 도달하면 호출을 진행하고 `BYPASSED` 알림을 시도합니다. 검사나 판정 저장에 실패한 경우에도 호출을 진행합니다.

[전체 설정 명세](https://github.com/miyu4u/hermes-guiderails/blob/main/docs/CONTRACT.md) · [규칙 스키마](https://github.com/miyu4u/hermes-guiderails/blob/main/src/guiderails/schemas/pattern-set.v1.schema.json)

모든 기본값과 허용 범위는 런타임에서 생성하는 [설정 명세](../config-spec/)를 확인하세요.
