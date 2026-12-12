---
title: 최종 응답과 추론
description: Hermes 프로필에서 선택적으로 출력 검사를 켭니다.
---

두 출력 검사의 기본값은 꺼짐입니다. 프로필 설정에 아래 항목을 병합하고 Hermes를 다시 시작하세요.

```yaml
schema_version: 1
response: {enabled: true, mode: observe}
reasoning: {enabled: true, mode: advisory}
```

`docs.no-tbd`의 `scopes`를 `[artifact.text, assistant.text, assistant.reasoning]`으로 바꾸고 `revision`을 올리세요. `arguments` 선택자가 있는 규칙은 도구 전용 ID로 분리하세요.

## 출력 검사 흐름

활성화한 범위마다 해당 후보를 검사합니다. 아래 흐름은 규칙에 일치했을 때의 처리 과정입니다.

```mermaid
flowchart TD
    A[규칙에 일치한 출력] --> B{검사 범위}
    B -->|assistant.text| C{응답 모드}
    B -->|assistant.reasoning| D{추론 모드}
    C -->|observe| E[경고 추가]
    C -->|strict| F[응답 교체]
    D -->|advisory| G[경고 기록]
    D -->|strict| H[평문 제거]
```

## 최종 응답

Hermes에 최종 응답에 `[TBD]`를 넣도록 요청하세요. `observe`는 응답 끝에 규칙 ID가 담긴 경고를 추가합니다. `strict`는 일치한 응답을 아래 문구로 교체합니다. `response.mode`를 생략하면 프로필 모드를 따릅니다. 응답 감지는 도구 거절 횟수에 포함되지 않습니다.

> This reply was withheld because it violated a Guiderails rule.

검증된 native Codex Responses 경로에서는 재전송할 최종 메시지의 평문 항목 제거도 시도합니다. 감사 기록에서 처리 결과를 별도로 확인하세요. 이미 스트리밍한 텍스트는 화면에 남습니다. [응답 처리 조건](https://github.com/miyu4u/hermes-guide-rails/blob/main/docs/RESPONSES.md)

## 평문 추론

검증된 Hermes 빌드의 프로세스 내부 OpenAI Chat Completions 경로에서 지원합니다. `advisory`는 원문을 유지하고 규칙 ID를 기록합니다. `strict`는 일치하는 평문 후보를 제거합니다. Codex와 서명된 데이터, 내부 형식을 읽을 수 없는 데이터는 대상에서 제외합니다. [추론 처리 조건](https://github.com/miyu4u/hermes-guide-rails/blob/main/docs/REASONING.md)
