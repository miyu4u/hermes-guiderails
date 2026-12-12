---
title: 지원 범위
description: Guiderails가 검사하는 Hermes 작업과 제공자별 기능을 확인합니다.
---

## 실행 환경

Linux 또는 macOS에서 Hermes Agent와 함께 사용합니다. 플러그인은 `regex`, `PyYAML`, `jsonschema`에 의존합니다. 프로젝트에서 네이티브 출력 검사를 검증한 Hermes 버전은 [`a428f53`](https://github.com/NousResearch/hermes-agent/commit/a428f5344f777ccafe389c79d5b09384abef1437)이며 Python 3.14.9를 사용했습니다. `hermes --version`과 [설치 확인 절차](../install/)로 현재 환경을 확인하세요.

## 도구 호출

| 작업 | 검사 내용 |
| --- | --- |
| `write_file`, `edit`, `edit_file`, `patch` | 지원하는 쓰기·정확 교체·v4a 패치의 변경 후 파일 전체입니다. 절대 경로나 `~/`를 사용하세요. |
| MCP | 인자의 문자열 값입니다. 도구명과 경로로 선택할 수 있습니다. 원격 저장 결과는 서비스에서 확인하세요. |
| `read_file`, `search_files` | 직접 호출 시 인자 형식과 기본 크기 한도를 확인합니다. |
| 터미널과 코드 실행 | `pattern`은 전달된 인자를 검사합니다. `verified`는 터미널·코드 실행과 효과를 확인할 수 없는 외부 작업을 거절합니다. |

로컬 백엔드나 상대 경로 기준을 확인할 수 없으면 Hermes가 호출을 계속 처리합니다. 교체 위치가 모호하면 편집을 중단할 수 있습니다. 다른 앱에서 직접 수행한 편집은 Hermes 훅을 거치지 않습니다.

## 모델 출력

- `assistant.text` — `response.enabled`를 켜면 조립한 최종 응답을 검사합니다. 검증된 네이티브 Codex Responses 경로에서는 재전송할 최종 평문 메시지 항목도 제거할 수 있습니다. 본문 교체와 재전송 항목 제거 결과는 각각 기록합니다.
- `assistant.reasoning` — `reasoning.enabled`를 켜면 검증된 프로세스 내부 OpenAI Chat Completions 경로의 평문을 검사합니다. Codex와 서명된 데이터, 내용을 읽을 수 없는 데이터는 제외합니다.
- 이미 스트리밍한 텍스트는 화면에 남습니다. 중간 진행 메시지와 `tool.result`는 네이티브 검사 대상에서 제외됩니다.

[도구 예제](../tools/) · [출력 설정](../responses/)
