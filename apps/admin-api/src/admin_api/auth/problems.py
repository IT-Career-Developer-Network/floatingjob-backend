"""도메인 예외 -> RFC 9457 Problem Details 매핑.

라우트마다 try/except로 에러를 조립하지 않고, 여기서 한 번만 등록해두면
aws_lambda_powertools가 예외 타입을 보고 자동으로 이 핸들러를 호출합니다.
"""

from collections.abc import Callable
from http import HTTPStatus

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response

from admin_api.auth.schemas import ProblemDetail
from admin_api.auth.service import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidInviteError,
    InvalidTotpCodeError,
    NotAuthenticatedError,
    TotpNotPendingError,
)

PROBLEM_BASE_URL = "https://floatingjob.com/errors"

# (예외 타입, URL slug, title, status, detail 메시지)
_PROBLEMS: list[tuple[type[Exception], str, str, HTTPStatus, str]] = [
    (
        InvalidCredentialsError,
        "invalid-credentials",
        "Invalid Credentials",
        HTTPStatus.UNAUTHORIZED,
        "이메일, 비밀번호 또는 TOTP 코드가 올바르지 않습니다.",
    ),
    (
        NotAuthenticatedError,
        "not-authenticated",
        "Not Authenticated",
        HTTPStatus.UNAUTHORIZED,
        "로그인이 필요합니다.",
    ),
    (
        TotpNotPendingError,
        "totp-not-pending",
        "TOTP Setup Not Pending",
        HTTPStatus.BAD_REQUEST,
        "TOTP 설정이 시작되지 않았습니다. 먼저 /totp/setup을 호출하세요.",
    ),
    (
        InvalidTotpCodeError,
        "invalid-totp-code",
        "Invalid TOTP Code",
        HTTPStatus.BAD_REQUEST,
        "TOTP 코드가 올바르지 않습니다.",
    ),
    (
        EmailAlreadyExistsError,
        "email-already-exists",
        "Email Already Exists",
        HTTPStatus.CONFLICT,
        "이미 등록된 이메일입니다.",
    ),
    (
        InvalidInviteError,
        "invalid-invite",
        "Invalid Invite",
        HTTPStatus.BAD_REQUEST,
        "초대 링크가 유효하지 않거나 만료되었습니다.",
    ),
]


def register_exception_handlers(app: APIGatewayHttpResolver) -> None:
    for exc_class, slug, title, status, detail in _PROBLEMS:
        app.exception_handler(exc_class)(_make_handler(slug, title, status, detail))


def _make_handler(
    slug: str, title: str, status: HTTPStatus, detail: str
) -> Callable[[Exception], Response[str]]:
    def handler(_exc: Exception) -> Response[str]:
        # Powertools는 content_type이 "application/json"으로 시작할 때만 body를
        # 자동 직렬화합니다. "application/problem+json"은 여기 해당 안 되므로
        # (Response.is_json이 startswith 검사라 걸리지 않음) 직접 JSON 문자열로
        # 만들어서 넘깁니다.
        problem = ProblemDetail(
            type=f"{PROBLEM_BASE_URL}/{slug}",
            title=title,
            status=status,
            detail=detail,
        )
        return Response(
            status_code=status,
            content_type="application/problem+json",
            body=problem.model_dump_json(),
        )

    return handler
