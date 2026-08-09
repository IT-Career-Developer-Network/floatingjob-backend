"""인증 HTTP 요청을 받아 Service를 실행하고, 결과를 클라이언트에게 보낼 HTTP 응답으로 만듭니다."""

from http import HTTPStatus
from typing import cast

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.event_handler.api_gateway import Router
from aws_lambda_powertools.utilities.data_classes import APIGatewayProxyEventV2

from api.auth.schemas import LoginRequest, SignupRequest, TokenResponse, UserResponse
from api.auth.service import AuthService, NotAuthenticatedError

router = Router()  # type: ignore[no-untyped-call]
_service = AuthService()


def _bearer_token() -> str:
    """현재 요청에서 Bearer 토큰을 꺼내고, 헤더 형식이 잘못되면 인증을 거부합니다.

    여기서는 헤더 형식만 확인합니다. 토큰의 서명과 만료 검증은 Service를 거쳐
    security.py가 담당합니다.
    """
    event = cast(APIGatewayProxyEventV2, router.current_event)
    authorization = event.headers.get("authorization")
    if authorization is None:
        raise NotAuthenticatedError

    scheme, separator, token = authorization.partition(" ")
    if scheme.casefold() != "bearer" or not separator or not token.strip():
        raise NotAuthenticatedError
    return token.strip()


@router.post("/signup")
def signup(body: SignupRequest) -> Response[UserResponse]:
    """검증된 가입 요청을 Service에 전달하고 생성된 사용자를 201로 반환합니다."""
    user = _service.signup(email=str(body.email), password=body.password)
    return Response(
        status_code=HTTPStatus.CREATED,
        content_type=content_types.APPLICATION_JSON,
        body=UserResponse.model_validate(user),
    )


@router.post("/login")
def login(body: LoginRequest) -> Response[TokenResponse]:
    """자격 증명을 Service에서 확인하고 발급된 Access Token을 반환합니다."""
    token = _service.login(email=str(body.email), password=body.password)
    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body=TokenResponse(access_token=token),
    )


@router.get("/me")
def me() -> Response[UserResponse]:
    """요청 토큰으로 식별한 현재 사용자를 외부 공개 필드만 담아 반환합니다."""
    user = _service.get_current_user(_bearer_token())
    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body=UserResponse.model_validate(user),
    )
