from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class StatusResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ProblemDetail(BaseModel):
    """RFC 9457(Problem Details for HTTP APIs) 응답 본문."""

    type: str
    title: str
    status: int
    detail: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
    # TOTP가 활성화된 계정만 요구됩니다. 비활성 계정은 무시됩니다.
    totp_code: str | None = None


class MeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    totp_enabled: bool


class TotpSetupResponse(BaseModel):
    secret: str
    provisioning_uri: str


class TotpConfirmRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6)


class InviteAdminRequest(BaseModel):
    email: EmailStr


class InviteAdminResponse(BaseModel):
    # 초대 토큰 원문은 이 응답에만 담기고 DB에는 해시만 남습니다.
    # 실제 서비스에선 이메일 발송으로 대체해야 합니다 (지금은 이메일 발송 인프라가 없어
    # API 응답으로 직접 반환합니다).
    token: str


class AcceptInviteRequest(BaseModel):
    token: str
    password: str = Field(min_length=8)
