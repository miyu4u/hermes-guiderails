# Reasoning 검사와 평문 후보 후처리

## 설정

Profile의 `guiderails/config.yaml`에서 reasoning 기능을 활성화한다. 기본값은 `enabled: false`와 `mode: advisory`다.


```yaml
schema_version: 1
reasoning:
  enabled: true
  mode: strict
```

규칙의 `scopes`에 `assistant.reasoning`을 지정한다. 공통 규칙 엔진이 각 평문 사본을 규칙의 NFC·대소문자 설정에 따라 검사한다. Advisory는 일치한 원문을 유지하며 logger 경고와 규칙 ID·검사 필드의 감사 이벤트를 남긴다. Strict는 일치가 확인되면 지원 평문 사본 전체를 저장 후보 생성 전에 제거한다. 최종 답변과 tool call·result는 유지한다.

## 고정된 호스트 계약

이 계약의 원 검증 Hermes revision은 `a428f5344f777ccafe389c79d5b09384abef1437`다. `reasoning.py`의 fingerprint는 intake, normalization, hook payload, normalized types, Chat Completions transport의 다섯 파일을 확인한다. 파일 변경이나 import 실패는 `unsupported_host`로 기록한다. Plugin 재로드 시 계약을 다시 검사한다. 현재 공개 검증 환경은 [검증 환경 정본](verified-output-environment.json)을 참조한다.

Hermes가 생성한 `NormalizedResponse`는 `post_api_request`에 live 객체로 전달되고, 해당 callback 이후 반환·저장·후속 요청 후보에 사용된다. 호스트의 공식 hook은 observer 계약이며 callback 반환값은 무시된다. Guiderails의 Strict 효과는 위 파일 fingerprint와 객체 layout을 검증한 경로에 한정된다. 코어 수정과 monkey patch는 사용하지 않는다.

## 지원표

| 경로 또는 payload | 처리 결과 |
| --- | --- |
| 고정 호스트, `in_process`, `provider=openai`, `api_mode=chat_completions`, `https://api.openai.com/v1` | 아래 평문 필드 검사 및 Strict 제거 |
| `NormalizedResponse.reasoning` | 문자열 검사, 일치 시 `None`으로 변경 |
| `provider_data.reasoning_content` | 문자열 검사, 일치 시 mapping에서 제거 |
| 두 평문 필드가 서로 다른 내용인 경우 | 각각 검사하며 하나라도 일치하면 두 사본 모두 제거 |
| 빈 문자열·미제공 필드 | `empty`, 원문 유지 |
| live assistant 객체 부재 | `payload_unavailable` |
| 별도 SDK 객체·알 수 없는 필드 타입 | `unsupported_object` 또는 `unsupported_layout` |
| `reasoning_details`, Anthropic/Bedrock block, Codex item 및 알 수 없는 provider carrier | `protected_payload`, 전체 후보 유지 |
| DeepSeek·Kimi·Moonshot 이름을 포함하는 model·provider·base URL | 필수 echo 경로를 보존하며 `required_echo` 또는 `unsupported_provider` |
| Codex·Anthropic·Bedrock·custom endpoint | `unsupported_provider`, 전체 후보 유지 |
| `plugins.isolation: host` | `unsupported_isolation` |
| 호스트 파일 fingerprint 변경 | `unsupported_host` |

Provider가 reasoning을 노출하는지는 model과 API 응답에 따라 달라진다. 지원표는 오프라인 provider fixture의 후처리 계약을 나타낸다. 서명·암호화·필수 echo 데이터와 inline think tag는 변경 대상에서 제외한다. 향후 provider를 추가할 때는 해당 transport의 저장·재생성·필수 replay 계약과 fixture를 함께 추가한다.

## 감사와 실패 처리

일치 이벤트는 기존 `detected` 기록에 `surface=assistant.reasoning`, 규칙 ID, 검사 필드와 `decision`을 저장한다. 불일치·빈 값·미지원·검사 실패는 `reasoning_checked` 이벤트로 구분한다. reasoning 원문은 감사 저장 인자로 넘기지 않는다.

| decision | 의미 |
| --- | --- |
| `clear` | 검사 완료, 일치 없음 |
| `warned_allowed` | Advisory 일치, 원문 유지 |
| `removed` | 두 지원 접근자에서 평문 부재를 확인한 실제 제거 |
| `inspection_failed` | 엔진 검사 실패, 후보 유지 |
| `action_failed` | 제거 검증 실패, 기존 필드 복원 |

DB 감사 기록 실패는 logger에 별도로 남긴다. Strict 후처리는 턴 중단이나 자동 재시도를 수행하지 않는다.

`post_api_request`가 시간 초과하면 host는 콜백 완료를 기다리지 않고 계속 진행할 수 있다. 늦게 완료된 reasoning 후보 변경이나 `removed` 감사만으로 이미 저장된 transcript와 후속 요청에서 원문이 제거됐다고 판단할 수 없다. 이 시간 초과 경로의 durable 제거는 검증·보장 범위 밖이다.

## 스트리밍 경계

`on_stream_delta`는 이미 관찰된 reasoning delta의 문자 수와 `already_emitted` 이벤트를 남긴다. 각 delta의 평문을 저장하거나 규칙별 부분 검사에 사용하지 않는다. 분할된 텍스트의 일치 검사는 intake에서 완성된 평문을 대상으로 수행한다. Hook 전달은 비동기이므로 stream 이벤트의 부재만으로 미송출 상태를 판단할 수 없다. 이미 전달된 delta는 유지되며 모든 후처리 이벤트는 `display_action_applied=not_retracted`를 기록한다.

## 검증

`tests/e2e/test_reasoning.py`는 고정 SHA의 실제 plugin loader·intake·공통 규칙 엔진·SQLite를 사용한다. Advisory 보존과 NFC 일치, Strict 사본 제거, 반환값·DB 재열람·후속 request·plugin unload/load, 서명·암호화·echo·미지원 layout, 검사·조치 실패, 분할 delta 관찰과 실제 도구 실행·결과 replay를 오프라인 응답으로 검증한다. 테스트는 기존 `tests/run.py`의 격리 HOME·TMPDIR 및 `--require-native --native-sha` 계약을 따른다.

검증 결과: 고정 SHA의 최신 전체 runner 190개 통과, native 44개 포함, skip 0건이다. Reasoning 집중 native 12개가 통과했으며 새 adapter와 fixture의 LSP 진단은 0건이다. 전체 검증은 `--require-native --native-sha a428f5344f777ccafe389c79d5b09384abef1437`로 수행했다.
