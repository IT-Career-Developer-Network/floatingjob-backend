from http import HTTPStatus
from typing import cast

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.event_handler.api_gateway import Router
from aws_lambda_powertools.shared.cookies import Cookie, SameSite
from aws_lambda_powertools.utilities.data_classes import APIGatewayProxyEventV2

from admin_api.auth.schemas import LoginRequest, MeResponse
from admin_api.auth.security import SESSION_COOKIE_NAME
from admin_api.auth.service import SESSION_TTL, AuthService, InvalidCredentialsError

router = Router()  # type: ignore[no-untyped-call]
_service = AuthService()


def _read_session_token(cookies: list[str]) -> str | None:
    prefix = f"{SESSION_COOKIE_NAME}="
    for raw in cookies:
        if raw.startswith(prefix):
            return raw[len(prefix) :]
    return None


@router.post("/login")
def login(body: LoginRequest) -> Response[dict[str, str]]:
    try:
        token = _service.login(body.email, body.password)
    except InvalidCredentialsError:
        return Response(
            status_code=HTTPStatus.UNAUTHORIZED,
            content_type=content_types.APPLICATION_JSON,
            body={"message": "Invalid email or password"},
        )

    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body={"status": "ok"},
        cookies=[
            Cookie(
                name=SESSION_COOKIE_NAME,
                value=token,
                path="/",
                secure=True,
                http_only=True,
                max_age=int(SESSION_TTL.total_seconds()),
                same_site=SameSite.STRICT_MODE,
            )
        ],
    )


@router.get("/me")
def me() -> Response[MeResponse | dict[str, str]]:
    event = cast(APIGatewayProxyEventV2, router.current_event)
    token = _read_session_token(event.cookies)
    admin = _service.get_current_admin(token) if token else None
    if admin is None:
        return Response(
            status_code=HTTPStatus.UNAUTHORIZED,
            content_type=content_types.APPLICATION_JSON,
            body={"message": "Not authenticated"},
        )

    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body=MeResponse.model_validate(admin),
    )


@router.post("/logout")
def logout() -> Response[dict[str, str]]:
    event = cast(APIGatewayProxyEventV2, router.current_event)
    token = _read_session_token(event.cookies)
    if token:
        _service.logout(token)

    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body={"status": "ok"},
        cookies=[
            Cookie(
                name=SESSION_COOKIE_NAME,
                value="",
                path="/",
                secure=True,
                http_only=True,
                max_age=0,
                same_site=SameSite.STRICT_MODE,
            )
        ],
    )
