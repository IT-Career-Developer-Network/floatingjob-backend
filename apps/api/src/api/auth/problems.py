"""인증 예외를 RFC 9457 Problem Details 응답으로 바꿉니다."""

from http import HTTPStatus

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response

from api.auth.schemas import ProblemDetail
from api.auth.service import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    NotAuthenticatedError,
)

PROBLEM_BASE_URL = "https://floatingjob.com/errors"


def _problem_response(
    slug: str,
    title: str,
    status: HTTPStatus,
    detail: str,
) -> Response[str]:
    """Problem Details 형식의 JSON 응답을 만듭니다."""
    problem = ProblemDetail(
        type=f"{PROBLEM_BASE_URL}/{slug}",
        title=title,
        status=status,
        detail=detail,
    )
    # Powertools는 이 Content-Type의 body를 자동으로 JSON으로 바꾸지 않습니다.
    return Response(
        status_code=status,
        content_type="application/problem+json",
        body=problem.model_dump_json(),
    )


def _email_already_exists(_exception: Exception) -> Response[str]:
    return _problem_response(
        slug="email-already-exists",
        title="Email Already Exists",
        status=HTTPStatus.CONFLICT,
        detail="이미 가입된 이메일입니다.",
    )


def _invalid_credentials(_exception: Exception) -> Response[str]:
    return _problem_response(
        slug="invalid-credentials",
        title="Invalid Credentials",
        status=HTTPStatus.UNAUTHORIZED,
        detail="이메일 또는 비밀번호가 올바르지 않습니다.",
    )


def _not_authenticated(_exception: Exception) -> Response[str]:
    return _problem_response(
        slug="not-authenticated",
        title="Not Authenticated",
        status=HTTPStatus.UNAUTHORIZED,
        detail="유효한 인증 정보가 필요합니다.",
    )


def register_exception_handlers(app: APIGatewayHttpResolver) -> None:
    """인증 예외와 해당 HTTP 응답을 연결합니다."""
    app.exception_handler(EmailAlreadyExistsError)(_email_already_exists)
    app.exception_handler(InvalidCredentialsError)(_invalid_credentials)
    app.exception_handler(NotAuthenticatedError)(_not_authenticated)
