---
title: 파일과 도구 인자
description: 저장될 파일 전체와 도구에 전달하는 필드 중에서 검사 대상을 선택합니다.
---

## 검사 대상 선택 흐름

```mermaid
flowchart TD
    A[도구 호출] --> B{규칙 범위}
    B -->|artifact.text| C[편집 후 파일 구성]
    B -->|tool.arguments| D[인자 값 선택]
    C --> E[파일 전체 텍스트]
    D --> F[선택한 문자열 필드]
    E --> G[패턴 검사]
    F --> G
    G --> H[프로필 모드 적용]
```

## 저장할 파일 전체 검사

`write_file`, `edit`, `edit_file`, `patch`가 지원하는 형식에는 `artifact.text`를 사용하세요. 절대 경로나 `~/` 경로를 지정합니다. Hermes는 확장자에 관계없이 편집 후 파일 전체를 검사합니다. `edit_policy: introduced`로 설정해도 다른 문단에 남은 `[TBD]`가 감지됩니다. 예시: [첫 규칙](../first-rule/).

## Notion에 보낼 새 문장만 검사

Notion MCP 서버 키가 `notion`이면 프로필의 `guiderails` 아래에 `patterns/notion.no-tbd.yaml`로 저장하세요. 서버 키가 다르면 Hermes에 등록된 전체 도구명으로 변경하세요. `/guiderails reload`와 `/guiderails test notion.no-tbd`를 실행하세요.

```yaml
schema_version: 1
rules:
  - id: notion.no-tbd
    revision: 1
    enabled: true
    description: 게시 전에 임시 표식을 교체합니다.
    priority: 100
    scopes: [tool.arguments]
    arguments:
      - tool: mcp__notion__notion_update_page
        path: '/content_updates/*/new_str'
    matcher:
      type: match
      value: "[TBD]"
      case_sensitive: true
      normalization: nfc
    edit_policy: whole_result
    announce:
      instruction: 임시 표식을 확인된 날짜로 교체하세요.
    tests:
      positive: ["Release: [TBD]"]
      negative: ["Release: Nov 30"]
```

와일드카드가 배열의 각 항목을 선택합니다. 아래 인자에서 `old_str`의 표식은 검색에 쓰입니다. 규칙이 검사하는 `/content_updates/0/new_str`에 확정된 날짜가 있으므로 교체가 진행됩니다.

```json
{"content_updates": [{"old_str": "Release: [TBD]", "new_str": "Release: Nov 30"}]}
```

페이지 생성에는 `mcp__notion__notion_create_pages`의 `/pages/*/content`를 선택하세요. 인자 규칙은 실행 전에 전달할 값을 검사합니다. 저장된 결과는 페이지에서 확인하세요.
