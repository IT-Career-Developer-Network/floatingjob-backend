---
title: admin-api 비밀번호 해싱은 Lambda 메모리에 맞춰 parallelism을 1로 낮춘다
status: accepted
date: 2026-08-08
tags: [security, admin-api]
---

## Context

admin-api Lambda는 `apps/admin-api/template.local.yaml`의
`Globals.Function.MemorySize: 512`로 512MB를 쓴다. AWS Lambda는 메모리에
비례해 vCPU를 배정하며(1769MB당 vCPU 1개), 512MB에서는 실제 가용 코어가
1개 미만이다.

`argon2-cffi`의 `PasswordHasher` 기본값은 `parallelism=4`로, 물리 코어 4개가
있다고 가정한 값이다. 코어가 그만큼 없는 환경에서 parallelism만 높이면
계산이 여러 스레드로 쪼개지려다 서로 자원을 다투게 되어, 지연시간만 늘고
의도한 만큼의 계산 비용(보안 강도)은 나오지 않는다.

## Decision

admin-api의 비밀번호 해싱은 `PasswordHasher(time_cost=2, memory_cost=19456,
parallelism=1)`로 고정한다.

- `parallelism=1`: 512MB Lambda에서 가용한 코어 수에 맞춘 값
- `time_cost=2`, `memory_cost=19456`(19MiB): OWASP가 권장하는 Argon2id
  최소 구성값을 그대로 사용

### Alternatives Considered

- **기본값(parallelism=4) 유지**: 코어가 부족한 환경에서 스레드만 늘리는
  꼴이라 지연시간만 늘고 보안 강도 이득이 없다. 기각.

## Consequences

- admin-api Lambda의 `MemorySize`를 올리면(예: 1769MB 이상) 가용 vCPU가
  늘어나므로 `parallelism`도 같이 재검토해야 한다. 이 값과
  `template.local.yaml`의 `MemorySize`는 항상 같이 맞춰야 하는 짝이다.
- OWASP 최소 권장값을 썼으므로, 더 높은 계산 비용을 쓰는 강화된 해싱
  전략(메모리를 더 쓰는 구성 등)은 채택하지 않았다. 필요해지면 Lambda
  메모리 상향과 함께 재검토한다.
