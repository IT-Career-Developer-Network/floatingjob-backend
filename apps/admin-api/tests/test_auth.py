import json
from typing import Any

import pyotp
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


def _login(context: LambdaContext, totp_code: str | None = None) -> str:
    body: dict[str, Any] = {"email": EMAIL, "password": PASSWORD}
    if totp_code is not None:
        body["totp_code"] = totp_code
    response = lambda_handler(build_event("POST", "/login", body=body), context)
    assert response["statusCode"] == 200, response["body"]
    return _extract_session_cookie(response)


def test_totp_setup_and_confirm_enables_two_factor(admin: Admin, context: LambdaContext) -> None:
    cookie = _login(context)

    setup_response = lambda_handler(build_event("POST", "/totp/setup", cookies=[cookie]), context)
    assert setup_response["statusCode"] == 200
    secret = json.loads(setup_response["body"])["secret"]

    code = pyotp.TOTP(secret).now()
    confirm_response = lambda_handler(
        build_event("POST", "/totp/confirm", body={"code": code}, cookies=[cookie]), context
    )
    assert confirm_response["statusCode"] == 200

    # 이후 로그인은 TOTP 코드 없이는 거부됩니다.
    rejected = lambda_handler(
        build_event("POST", "/login", body={"email": EMAIL, "password": PASSWORD}), context
    )
    assert rejected["statusCode"] == 401

    accepted_cookie = _login(context, totp_code=pyotp.TOTP(secret).now())
    me_response = lambda_handler(build_event("GET", "/me", cookies=[accepted_cookie]), context)
    assert json.loads(me_response["body"])["totp_enabled"] is True


def test_totp_confirm_rejects_wrong_code(admin: Admin, context: LambdaContext) -> None:
    cookie = _login(context)
    lambda_handler(build_event("POST", "/totp/setup", cookies=[cookie]), context)

    response = lambda_handler(
        build_event("POST", "/totp/confirm", body={"code": "000000"}, cookies=[cookie]), context
    )

    assert response["statusCode"] == 400


def test_invite_then_accept_creates_new_admin(admin: Admin, context: LambdaContext) -> None:
    cookie = _login(context)
    invite_email = "invitee@example.com"

    invite_response = lambda_handler(
        build_event("POST", "/admins/invite", body={"email": invite_email}, cookies=[cookie]),
        context,
    )
    assert invite_response["statusCode"] == 201
    token = json.loads(invite_response["body"])["token"]

    accept_response = lambda_handler(
        build_event(
            "POST",
            "/admins/accept-invite",
            body={"token": token, "password": "another-strong-password"},
        ),
        context,
    )
    assert accept_response["statusCode"] == 201

    new_admin_login = lambda_handler(
        build_event(
            "POST",
            "/login",
            body={"email": invite_email, "password": "another-strong-password"},
        ),
        context,
    )
    assert new_admin_login["statusCode"] == 200


def test_invite_rejects_existing_email(admin: Admin, context: LambdaContext) -> None:
    cookie = _login(context)

    response = lambda_handler(
        build_event("POST", "/admins/invite", body={"email": EMAIL}, cookies=[cookie]), context
    )

    assert response["statusCode"] == 409


def test_accept_invite_rejects_reused_token(admin: Admin, context: LambdaContext) -> None:
    cookie = _login(context)
    invite_response = lambda_handler(
        build_event("POST", "/admins/invite", body={"email": "once@example.com"}, cookies=[cookie]),
        context,
    )
    token = json.loads(invite_response["body"])["token"]
    accept_body = {"token": token, "password": "another-strong-password"}

    first = lambda_handler(build_event("POST", "/admins/accept-invite", body=accept_body), context)
    assert first["statusCode"] == 201

    second = lambda_handler(build_event("POST", "/admins/accept-invite", body=accept_body), context)
    assert second["statusCode"] == 400


def test_invite_requires_authentication(context: LambdaContext) -> None:
    response = lambda_handler(
        build_event("POST", "/admins/invite", body={"email": "x@example.com"}), context
    )

    assert response["statusCode"] == 401
