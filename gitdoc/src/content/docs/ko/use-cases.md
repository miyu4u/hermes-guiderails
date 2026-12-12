---
title: 런타임 규칙 검사 활용 사례
description: Hermes Agent에서 문서 기한, Notion MCP 편집 인자, TypeScript 로깅 규칙에 Guiderails를 적용합니다.
---

원하지 않는 행동이 발생하는 위치에 맞춰 검사 범위를 선택합니다. 지원되는 호출은 실행 전에 후보를 규칙으로 검사하며 호출이 거절되면 모델에 교정 안내를 전달합니다. 실제 프로필에 적용하기 전에 규칙을 검증하세요.

## 문서: 모호한 기한 교정

지원되는 로컬 파일 쓰기에는 `artifact.text`를 사용하세요. 모호한 기한 또는 임시 표식을 감지하면 사용자에게 확정 날짜를 요청하고 해당 날짜로 다시 시도합니다. 파일 전체 검사에는 변경되지 않은 줄도 포함됩니다.

- [첫 규칙: 임시 표식 감지](../first-rule/)
- [저장소 예제: 모호한 기한](https://github.com/miyu4u/hermes-guiderails/blob/main/examples/patterns/ko.avoid-vague-timing.yaml)

## Notion: 제출할 내용만 검사

Notion MCP 서버에 전달할 텍스트는 `tool.arguments`로 검사하세요. 부분 편집의 경우 교체 위치를 찾는 기존 텍스트 대신 `/content_updates/*/new_str`를 선택합니다. 저장 결과는 페이지에서 별도로 확인하세요.

- [MCP 인자 선택자 안내](../tools/)
- [저장소 예제: 면책성 표현](https://github.com/miyu4u/hermes-guiderails/blob/main/examples/patterns/ko.avoid-meaning-disclaimer.yaml)

## TypeScript: 공통 로거 사용

문자열 매처로 지원되는 로컬 파일 후보에서 `console.log(`를 감지할 수 있습니다. 아래 예제는 모델에 프로젝트의 공통 로거를 사용하도록 안내합니다.

```yaml
schema_version: 1
rules:
  - id: ts.use-project-logger
    revision: 1
    enabled: true
    description: 프로젝트 공통 로거를 사용합니다.
    priority: 100
    scopes: [artifact.text]
    matcher:
      type: match
      value: "console.log("
      case_sensitive: true
      normalization: nfc
    edit_policy: whole_result
    announce:
      instruction: 프로젝트의 기존 로깅 모듈에서 공통 로거를 가져와 사용하세요.
    tests:
      positive: ["console.log('ready')"]
      negative: ["logger.info('ready')"]
```

문자열 매칭은 주석과 문자열도 검사하며 지원되는 파일 후보에는 TypeScript 외 파일도 포함됩니다. 실제 적용 전 검사 예제와 적용 범위를 조정하세요. 프로젝트의 기존 린트 및 테스트 도구와 병행할 수 있습니다.

## 시스템 프롬프트와 어떤 차이가 있나요?

시스템 프롬프트는 모델 생성 전에 행동 지침을 전달합니다. Guiderails는 런타임의 구체적인 후보를 규칙과 비교하고 위반 호출에 교정 안내를 전달합니다. 두 방식을 함께 사용할 수 있습니다. 검사 한도, 지원하지 않는 경로, 거절 한도 소진에 따라 호출이 진행될 수 있으므로 [지원 작업](../support/)과 [프로필 동작](../configuration/)을 확인하세요.

이 프로젝트는 [OMP TTSR](https://omp.sh/docs/ttsr)에서 영감을 얻었습니다. Guiderails의 Hermes 전용 훅, 검사 범위 및 관리 절차는 이 문서에서 확인할 수 있습니다.

[더 많은 규칙 예제](https://github.com/miyu4u/hermes-guiderails/tree/main/examples)
