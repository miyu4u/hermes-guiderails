# 최종 응답 검사와 Codex replay pruning

## 정책

응답 검사는 **기본 비활성**입니다. `response.enabled: true`를 설정하고 규칙의 `scopes`에 `assistant.text`를 추가합니다. `response.mode`를 생략하면 프로필의 mode를 따릅니다. 인자 선택자가 있는 규칙은 도구에만 적용됩니다.

- `observe`: 원문을 스트리밍하고 최종 응답 끝에 첫 일치 규칙 ID의 경고를 붙입니다. replay metadata는 유지합니다.
- `strict`: native 스트림 보류를 요청하고 최종 위반 본문을 `This reply was withheld because it violated a Guiderails rule.`로 교체합니다. 턴 중단·자동 재시도·교정문 생성은 수행하지 않습니다.
- 정상·불일치·비활성 경로는 기존 전달을 유지합니다. 검사 또는 판정 저장 실패 시 transform은 `None`을 반환합니다. 이 경로는 원문 전달을 허용합니다. Native held transform dispatch 자체가 실패하면 Hermes의 고정 보류 안내가 적용될 수 있습니다.

최종 응답 감사에는 대상(`surface: assistant.text`), 규칙 ID, 판정(`replaced` / `warned_allowed`), 요청·적용한 표시 조치(`replace` / `warn`)를 남깁니다. 응답 검사는 도구 거절 한도를 차감하지 않습니다. 발췌 보관 설정과 관계없이 응답 원문을 감사 저장소에 전달하지 않습니다.

## 검증한 native 계약

아래 SHA와 Python 버전은 이 계약의 원 검증 환경입니다. 현재 공개 기준은 [검증 환경 정본](verified-output-environment.json)에서 관리합니다.

검증 대상은 Hermes **`a428f5344f777ccafe389c79d5b09384abef1437`**, Python **3.14.9**, in-process plugin, 일반 **Codex Responses** conversation loop(`api_mode: codex_responses`)입니다. SHA는 테스트의 호환성 경계이며 실행 시 Git SHA를 강제 검사하지 않습니다.

1. `agent/turn_response_intake.py`는 응답을 정규화하고 assistant row 생성·저장 전에 `post_api_request`를 호출합니다. `assistant_message`는 실행 중인 `agent.transports.types.NormalizedResponse` 객체입니다. 별도 `response` 인자는 민감 정보를 정리한 관찰용 dictionary입니다.
2. `NormalizedResponse.codex_message_items`는 mutable `provider_data` dictionary의 접근자입니다. 플러그인은 해당 dictionary의 message-item list만 교체합니다. Core 함수, accessor, 기존 SQLite row는 수정하지 않습니다.
3. 도구 호출이 없는 완료 후보에 host의 `strip_think_blocks(...).strip()`을 적용한 뒤 검사합니다. 일반 최종 본문 경로인 `agent/turn_final_response.py`와 같은 정규화입니다. Anchored 규칙 `^금지$`는 `<think>benign</think>금지`와 최종 표시 본문 `금지`를 동일하게 판정합니다.
4. 일치한 최종 후보를 구성하는 알려진 평문 final message item을 제거합니다. 여러 part/item에 나뉜 위반도 후보 전체를 제거합니다. 같은 carrier의 평문 commentary item도 자체 일치 시 제거하며, 불일치 commentary는 유지합니다. 전체 list를 검증한 뒤 한 번 교체하므로 미지원 형식은 부분 변경하지 않습니다.
5. `transform_llm_output`은 조립된 최종 본문을 받아 별도로 검사·교체합니다. 이 훅에는 provider metadata가 전달되지 않습니다. 보류 전달은 공개 API `register_hook(..., hold_stream=True)`로 요청합니다.
6. Native Codex replay adapter는 `codex_message_items`를 우선 재생합니다. 최종 message item이 제거되면 교체된 assistant content로 재구성합니다. 본문 변환과 metadata pruning을 함께 수행하는 이유입니다.

제거 검증 범위는 일반 최종 본문 경로입니다. Reasoning 승격, 길이 연장 fragment 결합, 비정상 종료 등은 intake와 다른 최종 후보를 구성할 수 있습니다. 해당 분기에서는 최종 본문 교체와 replay 제거를 별도로 확인해야 합니다.

## 보존 대상과 미지원 데이터

응답 기능은 알려진 평문 assistant message item(`output_text` part와 알려진 final/commentary phase)만 제거합니다. `analysis` phase, 도구 호출·결과, ID·순서, `reasoning`, signed reasoning details/content blocks, `codex_reasoning_items`, encrypted/opaque reasoning, 그 밖의 provider 필드는 보존합니다. 별도로 활성화한 reasoning 검사에는 해당 기능의 계약이 적용됩니다.

알 수 없는 item key·phase, 평문 외 part, 불변 dictionary/list, non-native 응답 carrier는 미지원으로 기록합니다. 임의 provider 데이터를 재귀 검색하거나 삭제하지 않습니다. 알 수 없는 필드, 도구 payload, reasoning, 과거 row, provider log, 원격 저장소에는 원문이 남을 수 있습니다. `not_present`는 알려진 후보 message item이 없는 상태를 나타냅니다.

미지원 provider/runtime에서도 최종 본문 교체는 적용될 수 있습니다. Pruning 결과는 별도 감사합니다. 다른 plugin이 먼저 변환하거나 metadata를 변경하거나 훅을 우회할 수 있습니다. Hermes는 첫 비어 있지 않은 transform 결과를 사용하므로 최종 전달 본문은 host/client에서 확인해야 합니다.

## 감사와 durable 확인의 경계: timeout 포함

별도 intake 이벤트 `response_pruning`에는 다음을 기록합니다.

- `decision_rule_id`, 대상, session/turn/request 식별자
- `pruning_action: removed`, `not_present`, `unsupported`
- `pruned_message_count`, **`effect_state: local_mutation_only`**

예외는 best-effort `inspection_error`로 기록하며 `response_stage: pruning` 또는 `transform`, `decision: failed`로 구분합니다. 감사 저장·내보내기가 실패하면 이벤트가 없거나 pending 상태일 수 있습니다. 본문 교체와 pruning은 각각 성공·실패할 수 있습니다. 감사 저장과 Hermes transcript 저장은 별도 transaction입니다.

**`removed`는 로컬 carrier 변경을 나타냅니다. Durable 제거는 SQLite 재열람과 실제 후속 요청으로 확인합니다.** Native `post_api_request`는 timeout 시 원래 실행 흐름을 계속합니다. 시간 초과한 worker는 계속 실행될 수 있습니다. Core가 이전 list로 메시지를 생성·저장한 뒤 callback이 완료되면 로컬 `removed` 감사와 원문이 남은 SQLite/replay가 함께 존재할 수 있습니다. 늦은 transform 감사도 host dispatch 종료 뒤 기록될 수 있습니다. 시간 초과 경로에서는 로컬 감사만으로 end-to-end 성공을 판정할 수 없습니다. 공개 callback 취소·commit barrier가 제공되지 않아 이 경로의 durable 제거는 보장 범위에서 제외합니다.

Timeout 회귀 테스트는 event barrier로 intake를 멈추고 native timeout과 저장이 끝난 뒤 해제합니다. 늦은 `removed` 감사 이후에도 저장 원문과 첫 후속 wire 요청에 사본이 남는 결과를 검증합니다. 제때 완료되는 일반 fixture는 반환·SQLite 재열람·첫 후속 요청의 세 경계에서 제거를 검증합니다.

## 전달·생명주기 제한

- 이미 송출한 본문과 delta는 회수할 수 없습니다. Native held 세션은 최종 본문 스트리밍을 보류하며 advisory는 원문을 스트리밍합니다. 보류 계약을 우회하는 client/runtime은 제외합니다.
- 중단·abort, `length` 연장, 도구 호출이 있는 step, 알 수 없거나 미완료인 finish reason은 intake pruning 대상에서 제외합니다. 이후 최종 본문 교체만으로 이전 fragment/metadata 제거를 확인할 수 없습니다.
- Auxiliary call, Codex app-server 저장소, 원격 provider 저장소, 기존 transcript, trajectory/debug log, live native intake가 없는 runtime의 저장본은 제거하지 않습니다. DB migration과 기존 row 직접 재작성도 수행하지 않습니다.
- 모든 provider·Hermes revision, out-of-process 훅 직렬화, signed/opaque metadata 수정, runtime monkey patch는 지원 보장 범위에서 제외합니다.

## 정확한 SHA 재현 명령

설치·복구 없이 기존 Hermes committed dependency interpreter를 사용합니다. 설치 core의 기존 변경을 보존하려면 동일 HEAD의 clean local clone을 fixture로 만듭니다.

```sh
sha=a428f5344f777ccafe389c79d5b09384abef1437
fixture=$(mktemp -d)
git clone --shared --no-checkout /path/to/installed/hermes-agent "$fixture/core"
git -C "$fixture/core" checkout "$sha"
mkdir "$fixture/run"
# python에는 committed Hermes dependency environment의 bin/python 경로를 지정한다.
TMPDIR="$fixture/run" TMP="$fixture/run" TEMP="$fixture/run" \
PYTHONPATH="$fixture/core" "$python" tests/run.py \
  --require-native --native-sha "$sha" --report acceptance.json
```

Plugin root에서 실행합니다. `tests/run.py`는 clean full SHA를 확인하고 HOME/profile/credentials와 dependency 활성화를 격리합니다. 모델 Responses event는 결정적인 offline fixture입니다. Native discovery, hook dispatch, agent loop, 파일 handler, transcript SQLite, request replay는 실제 경로를 사용합니다. Live provider/network 동작은 이 검증 범위에서 제외합니다.

소스별 검증:

- `tests/unit/test_response.py`: 전체 형식 확인 후 변경, 미지원·불변 데이터, signed/opaque와 도구 데이터 보존
- `tests/e2e/test_core_integration.py`: 분할 delta·정상·기본 비활성·advisory, strict 고정 안내, 반환/SQLite/후속 원문 부재, 도구 쌍 ID·순서, signed/opaque 보존, anchored visible 정규화, 검사/저장/pruning 실패 분리, 미지원 경로, length/tool step 제외, barrier 기반 timeout/late completion
