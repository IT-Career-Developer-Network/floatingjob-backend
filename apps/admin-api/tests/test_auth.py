import json
from typing import Any

import pytest
from aws_lambda_powertools.utilities.typing import LambdaContext

from admin_api.auth.security import hash_password
from admin_api.handler import lambda_handler
from database.entities.admin import Admin
from database.session import session_scope

EMAIL = "admin@example.com"
PASSWORD = "correct-horse-battery"


@pytest.fixture
def context() -> LambdaContext:
    ctx = LambdaContext()
    ctx._function_name = "admin-api-test"
    ctx._memory_limit_in_mb = 512
    ctx._invoked_function_arn = "arn:aws:lambda:ap-northeast-2:123456789012:function:admin-api-test"
    ctx._aws_request_id = "5f8e9c1b-0000-4000-8000-000000000000"
    return ctx


@pytest.fixture
def admin() -> Admin:
    with session_scope() as session:
        record = Admin(email=EMAIL, password_hash=hash_password(PASSWORD))
        session.add(record)
        session.flush()
        session.refresh(record)
        return record


def build_event(
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
    cookies: list[str] | None = None,
) -> dict[str, Any]:
    """API Gateway HTTP API payload v2.0 이벤트를 만듭니다."""
    event: dict[str, Any] = {
        "version": "2.0",
        "routeKey": f"{method} {path}",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {"host": "example.execute-api.ap-northeast-2.amazonaws.com"},
        "requestContext": {
            "accountId": "123456789012",
            "apiId": "abc123",
            "domainName": "example.execute-api.ap-northeast-2.amazonaws.com",
            "domainPrefix": "example",
            "requestId": "5f8e9c1b-0000-4000-8000-000000000000",
            "routeKey": f"{method} {path}",
            "stage": "$default",
            "time": "01/Jan/2026:00:00:00 +0000",
            "timeEpoch": 1767225600000,
            "http": {
                "method": method,
                "path": path,
                "protocol": "HTTP/1.1",
                "sourceIp": "1.2.3.4",
                "userAgent": "pytest",
            },
        },
        "isBase64Encoded": False,
    }
    if body is not None:
        event["body"] = json.dumps(body)
        event["headers"]["content-type"] = "application/json"
    if cookies is not None:
        event["cookies"] = cookies
    return event


def _extract_session_cookie(response: dict[str, Any]) -> str:
    """Set-Cookie 문자열에서 'name=value' 부분만 뽑아, 요청 이벤트의 cookies 필드로 재사용합니다."""
    set_cookie: str = response["cookies"][0]
    return set_cookie.split(";", 1)[0]


def test_login_succeeds_with_correct_password(admin: Admin, context: LambdaContext) -> None:
    response = lambda_handler(
        build_event("POST", "/login", body={"email": EMAIL, "password": PASSWORD}), context
    )

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"status": "ok"}
    assert response["cookies"]


def test_login_rejects_wrong_password(admin: Admin, context: LambdaContext) -> None:
    response = lambda_handler(
        build_event("POST", "/login", body={"email": EMAIL, "password": "wrong-password"}),
        context,
    )

    assert response["statusCode"] == 401


def test_login_rejects_unknown_email(context: LambdaContext) -> None:
    response = lambda_handler(
        build_event("POST", "/login", body={"email": "nobody@example.com", "password": PASSWORD}),
        context,
    )

    assert response["statusCode"] == 401


def test_me_returns_admin_with_valid_session(admin: Admin, context: LambdaContext) -> None:
    login_response = lambda_handler(
        build_event("POST", "/login", body={"email": EMAIL, "password": PASSWORD}), context
    )
    cookie = _extract_session_cookie(login_response)

    response = lambda_handler(build_event("GET", "/me", cookies=[cookie]), context)

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["email"] == EMAIL


def test_me_rejects_missing_session(context: LambdaContext) -> None:
    response = lambda_handler(build_event("GET", "/me"), context)

    assert response["statusCode"] == 401


def test_logout_invalidates_session(admin: Admin, context: LambdaContext) -> None:
    login_response = lambda_handler(
        build_event("POST", "/login", body={"email": EMAIL, "password": PASSWORD}), context
    )
    cookie = _extract_session_cookie(login_response)

    logout_response = lambda_handler(build_event("POST", "/logout", cookies=[cookie]), context)
    assert logout_response["statusCode"] == 200

    me_response = lambda_handler(build_event("GET", "/me", cookies=[cookie]), context)
    assert me_response["statusCode"] == 401
