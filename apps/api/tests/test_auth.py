"""API Gateway 이벤트로 일반 사용자 인증의 성공·실패 경로를 검증합니다."""

import json
import os
from typing import Any

import jwt
import pytest
from apps.api.tests.http_event import build_event
from aws_lambda_powertools.utilities.typing import LambdaContext

from api.auth.security import JWT_ALGORITHM
from api.handler import lambda_handler


def signup(context: LambdaContext, email: str = "user@example.com") -> dict[str, Any]:
    """여러 테스트가 같은 정상 회원가입 요청을 재사용하기 위한 보조 함수입니다."""
    return lambda_handler(
        build_event(
            "POST",
            "/signup",
            {"email": email, "password": "password123"},
        ),
        context,
    )


def login(context: LambdaContext, password: str = "password123") -> dict[str, Any]:
    """여러 테스트가 같은 정상 로그인 요청을 재사용하기 위한 보조 함수입니다."""
    return lambda_handler(
        build_event(
            "POST",
            "/login",
            {"email": "user@example.com", "password": password},
        ),
        context,
    )


def test_signup_login_and_me(context: LambdaContext, clean_users: None) -> None:
    """가입한 사용자가 로그인 토큰으로 자기 정보를 조회할 수 있는지 검증합니다."""
    signup_response = signup(context, "USER@example.com")
    assert signup_response["statusCode"] == 201
    signup_body = json.loads(signup_response["body"])
    assert signup_body["email"] == "user@example.com"
    # API 응답을 통해 비밀번호나 저장 해시가 외부로 유출되면 안 됩니다.
    assert "password" not in signup_body
    assert "password_hash" not in signup_body

    login_response = login(context)
    assert login_response["statusCode"] == 200
    login_body = json.loads(login_response["body"])
    assert login_body["token_type"] == "bearer"

    me_response = lambda_handler(
        build_event(
            "GET",
            "/me",
            headers={"authorization": f"Bearer {login_body['access_token']}"},
        ),
        context,
    )
    assert me_response["statusCode"] == 200
    assert json.loads(me_response["body"]) == signup_body


def test_signup_rejects_duplicate_email(context: LambdaContext, clean_users: None) -> None:
    """대소문자만 다른 동일 이메일도 별도 계정으로 가입되지 않는지 검증합니다."""
    assert signup(context)["statusCode"] == 201

    response = signup(context, "USER@example.com")

    assert response["statusCode"] == 409
    assert response["headers"]["Content-Type"] == "application/problem+json"
    assert json.loads(response["body"])["type"].endswith("/email-already-exists")


def test_signup_rejects_invalid_email_and_short_password(
    context: LambdaContext,
) -> None:
    """잘못된 입력이 Service 전에 요청 검증 단계에서 422가 되는지 확인합니다."""
    response = lambda_handler(
        build_event("POST", "/signup", {"email": "invalid", "password": "short"}),
        context,
    )

    assert response["statusCode"] == 422


@pytest.mark.parametrize("password", ["wrong-password", "wrong"])
def test_login_rejects_wrong_password(
    context: LambdaContext, clean_users: None, password: str
) -> None:
    """가입 규칙보다 짧은 오답도 입력 오류 422가 아닌 인증 실패 401인지 확인합니다."""
    assert signup(context)["statusCode"] == 201

    response = login(context, password)

    assert response["statusCode"] == 401
    assert json.loads(response["body"])["type"].endswith("/invalid-credentials")


@pytest.mark.parametrize("authorization", [None, "Basic abc", "Bearer invalid-token"])
def test_me_rejects_missing_or_invalid_token(
    context: LambdaContext,
    authorization: str | None,
) -> None:
    """없음·다른 인증 방식·깨진 토큰을 모두 동일한 401로 거부하는지 확인합니다."""
    headers = {"authorization": authorization} if authorization else None

    response = lambda_handler(build_event("GET", "/me", headers=headers), context)

    assert response["statusCode"] == 401
    assert json.loads(response["body"])["type"].endswith("/not-authenticated")


def test_me_rejects_expired_token(context: LambdaContext) -> None:
    """서명 형식이 맞더라도 만료된 JWT는 현재 사용자 조회에 쓸 수 없음을 검증합니다."""
    expired_token = jwt.encode(
        {
            "sub": "12345678-1234-5678-1234-567812345678",
            "iat": 1,
            "exp": 2,
            "iss": "floatingjob-api",
            "aud": "floatingjob-users",
        },
        os.environ["AUTH_JWT_SECRET"],
        algorithm=JWT_ALGORITHM,
    )

    response = lambda_handler(
        build_event("GET", "/me", headers={"authorization": f"Bearer {expired_token}"}),
        context,
    )

    assert response["statusCode"] == 401
