from http import HTTPStatus
from typing import Any, cast

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.event_handler.api_gateway import Router
from aws_lambda_powertools.shared.cookies import Cookie, SameSite
from aws_lambda_powertools.utilities.data_classes import APIGatewayProxyEventV2

from admin_api.auth.schemas import (
    AcceptInviteRequest,
    ErrorResponse,
    InviteAdminRequest,
    InviteAdminResponse,
    LoginRequest,
    MeResponse,
    StatusResponse,
    TotpConfirmRequest,
    TotpSetupResponse,
)
from admin_api.auth.security import SESSION_COOKIE_NAME
from admin_api.auth.service import (
    SESSION_TTL,
    AuthService,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidInviteError,
    InvalidTotpCodeError,
    TotpNotPendingError,
)
from database.entities.admin import Admin

router = Router()  # type: ignore[no-untyped-call]
_service = AuthService()


def _read_session_token(cookies: list[str]) -> str | None:
    prefix = f"{SESSION_COOKIE_NAME}="
    for raw in cookies:
        if raw.startswith(prefix):
            return raw[len(prefix) :]
    return None


def _current_event() -> APIGatewayProxyEventV2:
    return cast(APIGatewayProxyEventV2, router.current_event)


def _require_admin() -> Admin | None:
    """세션 쿠키로 로그인한 관리자를 반환하거나, 없으면 None."""
    token = _read_session_token(_current_event().cookies)
    return _service.get_current_admin(token) if token else None


def _unauthorized(message: str = "Not authenticated") -> Response[Any]:
    return Response(
        status_code=HTTPStatus.UNAUTHORIZED,
        content_type=content_types.APPLICATION_JSON,
        body=ErrorResponse(message=message),
    )


@router.post("/login")
def login(body: LoginRequest) -> Response[StatusResponse | ErrorResponse]:
    try:
        token = _service.login(body.email, body.password, body.totp_code)
    except InvalidCredentialsError:
        return Response(
            status_code=HTTPStatus.UNAUTHORIZED,
            content_type=content_types.APPLICATION_JSON,
            body=ErrorResponse(message="Invalid email, password, or TOTP code"),
        )

    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body=StatusResponse(),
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
def me() -> Response[MeResponse | ErrorResponse]:
    admin = _require_admin()
    if admin is None:
        return _unauthorized()

    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body=MeResponse.model_validate(admin),
    )


@router.post("/logout")
def logout() -> Response[StatusResponse]:
    token = _read_session_token(_current_event().cookies)
    if token:
        _service.logout(token)

    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body=StatusResponse(),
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


@router.post("/totp/setup")
def setup_totp() -> Response[TotpSetupResponse | ErrorResponse]:
    admin = _require_admin()
    if admin is None:
        return _unauthorized()

    secret, provisioning_uri = _service.setup_totp(admin.id)
    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body=TotpSetupResponse(secret=secret, provisioning_uri=provisioning_uri),
    )


@router.post("/totp/confirm")
def confirm_totp(body: TotpConfirmRequest) -> Response[StatusResponse | ErrorResponse]:
    admin = _require_admin()
    if admin is None:
        return _unauthorized()

    try:
        _service.confirm_totp(admin.id, body.code)
    except TotpNotPendingError, InvalidTotpCodeError:
        return Response(
            status_code=HTTPStatus.BAD_REQUEST,
            content_type=content_types.APPLICATION_JSON,
            body=ErrorResponse(message="Invalid or missing TOTP setup"),
        )

    return Response(
        status_code=HTTPStatus.OK,
        content_type=content_types.APPLICATION_JSON,
        body=StatusResponse(),
    )


@router.post("/admins/invite")
def invite_admin(body: InviteAdminRequest) -> Response[InviteAdminResponse | ErrorResponse]:
    admin = _require_admin()
    if admin is None:
        return _unauthorized()

    try:
        token = _service.invite_admin(admin.id, body.email)
    except EmailAlreadyExistsError:
        return Response(
            status_code=HTTPStatus.CONFLICT,
            content_type=content_types.APPLICATION_JSON,
            body=ErrorResponse(message="Email already registered"),
        )

    return Response(
        status_code=HTTPStatus.CREATED,
        content_type=content_types.APPLICATION_JSON,
        body=InviteAdminResponse(token=token),
    )


@router.post("/admins/accept-invite")
def accept_invite(body: AcceptInviteRequest) -> Response[StatusResponse | ErrorResponse]:
    try:
        _service.accept_invite(body.token, body.password)
    except InvalidInviteError:
        return Response(
            status_code=HTTPStatus.BAD_REQUEST,
            content_type=content_types.APPLICATION_JSON,
            body=ErrorResponse(message="Invalid or expired invite"),
        )

    return Response(
        status_code=HTTPStatus.CREATED,
        content_type=content_types.APPLICATION_JSON,
        body=StatusResponse(),
    )
