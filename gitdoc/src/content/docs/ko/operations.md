---
title: 세션 문제 해결
description: 활성 규칙과 감사 기록을 확인하고 플러그인을 제거합니다.
---

## 활성 규칙 찾기

```text
/guiderails status
/guiderails list
/guiderails reload
/guiderails test docs.no-tbd
```

목록에 규칙이 없으면 현재 프로필 홈과 `guiderails/patterns/` 위치를 대조하세요. ID 중복과 예제 실패 여부를 확인하세요. reload는 규칙 파일을 읽습니다. `config.yaml` 변경은 새 플러그인 런타임에서 반영됩니다.

## 판정 확인

```text
/guiderails stats
/guiderails report
```

- `BLOCKED` — 규칙 ID와 저장될 파일 전체를 확인하세요. 기존 줄에 남은 표현도 검사 대상입니다.
- `WARNED` — 해당 규칙의 세션 내 거절 횟수와 `max_rejections`를 비교하세요.
- `BYPASSED` — 후보 크기와 검사 한도를 확인하세요.

여러 규칙을 동시에 검사하면 먼저 확인한 위반으로 판정합니다. SQLite에 감지와 판정을 함께 저장합니다. JSONL 내보내기에 실패한 이벤트도 저장 건수나 용량 한도에 도달하면 오래된 순서로 삭제될 수 있습니다. 별도 작업자가 저장 순서대로 재시도합니다. `/guiderails status`로 대기 건수를 확인합니다. 알림 표시는 Hermes 클라이언트에 따라 다릅니다.

## 테스트 설치 제거

Hermes를 종료하고 셸에서 다음 명령을 실행하세요. 새 세션에서 결과를 확인하세요. 프로필 설정, 규칙과 이력은 `<profile-home>/guiderails/`에 별도로 저장됩니다.

```sh
profile=guiderails-test
hermes --profile "$profile" plugins disable guiderails
hermes --profile "$profile" plugins remove guiderails
hermes --profile "$profile" plugins list --user
```

규칙 초안과 승인의 절차는 [규칙 관리](../rule-management/)를 확인하세요.
