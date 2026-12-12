---
title: Config 스펙
description: config.yaml v1 기본값, 허용 범위와 안내 문구 설정입니다.
---

`<profile-home>/guiderails/config.yaml` · 최대 64 KiB입니다. 필수 키는 `schema_version: 1`입니다. 파일이 없으면 기본값을 적용하고, 중첩 항목은 키별로 병합합니다. 파일을 수정한 뒤 Hermes 세션을 새로 여세요.

## 프로필 예제

세션에서 규칙마다 일치한 호출을 최대 두 번 거절합니다. `assistant.text` 범위의 규칙에 일치한 최종 응답에는 경고를 표시합니다.

```yaml
schema_version: 1
mode: strict
max_rejections: 2
response:
  enabled: true
  mode: observe
limits:
  regex_timeout_ms: 20
logging:
  excerpts: false
  max_outbox: 10000
```

## 도구와 출력

| 키 | 기본값 | 허용값 |
| --- | --- | --- |
| `mode` | `strict` | `strict` / `observe` |
| `effect_policy` | `pattern` | `pattern` / `verified` |
| `max_rejections` | 3 | 0 이상 정수. 0이면 첫 감지부터 경고합니다. |
| `response.enabled` | `false` | `true` / `false` |
| `response.mode` | `mode` 상속 | `strict` / `observe` |
| `reasoning.enabled` | `false` | `true` / `false` |
| `reasoning.mode` | `advisory` | `advisory` / `strict` |

점은 YAML의 중첩 구조를 나타냅니다. 예를 들어 `enabled`는 `response` 아래에 둡니다. 관련 문서: [작업별 지원 범위](../support/) · [프로필 설정](../configuration/)

## limits

크기와 개수는 정수입니다. 시간은 키에 표시된 단위로 0보다 크고 60,000 이하인 수를 받습니다.

| 키 | 기본값 | 허용값 |
| --- | --- | --- |
| `max_candidate_bytes` | 1,048,576 | 1–16,777,216 |
| `max_rules` | 1,000 | 1–1,000 |
| `max_pattern_chars` | 4,096 | 1–4,096 |
| `max_hits` | 10,000 | 1–10,000 |
| `regex_timeout_ms` | 20 | (0, 60,000] ms |
| `max_inspection_ms` | 1,000 | (0, 60,000] ms |
| `compile_timeout_seconds` | 2 | (0, 60,000] s |
| `diff_timeout_ms` | 1,000 | (0, 60,000] ms |

## logging

숫자 설정은 정수입니다. 파일 크기와 UTC 날짜 변경 여부로 로그를 교체합니다. `max_outbox`는 내보내기 대기 건수의 한도입니다. 발췌는 지원하는 감지에 적용하며 최종 응답과 추론은 메타데이터만 기록합니다.

| 키 | 기본값 | 허용값 |
| --- | --- | --- |
| `rotate_bytes` | 10,485,760 | 1–1,073,741,824 |
| `rotate_utc_daily` | `true` | `true` / `false` |
| `retention_days` | 30 | 1–3,650 |
| `max_archive_bytes` | 209,715,200 | 1–10,737,418,240 |
| `max_outbox` | 10,000 | 2–1,000,000 |
| `excerpts` | `false` | `true` / `false` |
| `excerpt_chars` | 160 | 1–1,024 |
| `excerpt_retention_days` | 1 | 1–30 |

## guidance_templates

메시지 키마다 비어 있지 않은 문자열을 지정합니다. 기본값은 빈 매핑이며 내장 문구를 사용합니다. 아래 자리표시자는 이름 그대로 모두 넣으세요. 중괄호 자체는 `{{`와 `}}`로 씁니다.

- `correction`: `{rule_id}`, `{description}`, `{instruction}`, `{continuation}`
- `warning`: `{rule_id}`, `{description}`, `{instruction}`
- 일반 문구: `continuation`, `ambiguous_file_format`, `ambiguous_or_fuzzy_edit`, `inspection_rejection`, `invalid_tool_payload`, `human_approval_required`

잘못된 템플릿 항목은 오류를 기록하고 해당 내장 문구를 사용합니다. 정의되지 않은 템플릿 이름은 무시합니다. 나머지 설정에서 정의되지 않은 키를 사용하면 검증에 실패합니다.

## 스키마 검증 항목

아래 값은 스키마에서 형식을 검사합니다. 거절된 호출의 기록은 규칙의 `keep`으로, 세션 한도는 `max_rejections`로 설정하세요. 재시도 시점은 모델이 결정합니다.

| 키 | 기본값 | 허용값 |
| --- | --- | --- |
| `context_mode` | `discard` | `discard` / `keep` |
| `display.on_interrupt` | `mark` | `mark` / `retract` |
| `retry.max_retries` | 3 | 정수 0–100 |
| `retry.max_turn_retries` | 6 | 정수 0–1,000 |
| `retry.max_session_blocks` | 3 | 정수 0–100 |
| `retry.max_elapsed_seconds` | 120 | (0, 86,400] s |
| `semantic.enabled` | `false` | `false` |

[설정 스키마와 기본값](https://github.com/miyu4u/hermes-guide-rails/blob/main/src/guiderails/config.py)
