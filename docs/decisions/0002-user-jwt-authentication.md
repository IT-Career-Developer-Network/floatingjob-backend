---
title: 일반 사용자 인증은 자체 관리 JWT를 사용한다
status: accepted
date: 2026-08-08
tags: [security, api, authentication]
---

## Context

일반 사용자 인증은 이메일과 비밀번호로 회원가입·로그인하고, API 요청에서
현재 사용자를 식별해야 한다. Issue #1은 사용자 Entity와 비밀번호 해시 저장을
요구하며, 소셜 로그인·SSO·MFA·이메일 인증은 범위에서 제외한다.

관리자 인증은 즉시 세션 무효화가 중요한 소수 고위험 계정을 대상으로 하지만,
일반 사용자 API는 요청마다 서버 측 세션을 조회하지 않는 확장 가능한 인증 정보가
필요하다.

## Decision

일반 사용자의 비밀번호는 애플리케이션 DB에서 Argon2id로 해시하여 관리하고,
로그인 성공 시 30분 유효한 HS256 JWT Access Token을 발급한다. API는 Bearer
토큰의 서명·만료·issuer·audience를 검증한 뒤 `sub`의 사용자 UUID를 DB에서
확인한다.

JWT 서명 키는 `AUTH_JWT_SECRET` 환경변수로 주입하며 코드나 저장소에 넣지 않는다.

## Consequences

- 비밀번호 해시는 관리자 인증 PR #6에서 검토된 Argon2id 설정
  (`time_cost=2`, `memory_cost=19456`, `parallelism=1`)을 공유한다. API Lambda의
  512MB 메모리를 변경하면 해시 설정도 함께 재검토한다.
- JWT는 만료 전 서버에서 개별 토큰을 즉시 폐기할 수 없다. 강제 로그아웃이나
  Refresh Token이 필요해지면 별도 저장소와 폐기 전략을 결정해야 한다.
- `AUTH_JWT_SECRET`을 교체하면 기존 Access Token은 모두 무효화된다.
