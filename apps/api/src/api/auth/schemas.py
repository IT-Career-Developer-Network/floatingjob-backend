"""인증 API 경계에서 요청을 검증하고 외부에 공개할 응답 필드를 제한합니다."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class _EmailRequest(BaseModel):
    """회원가입과 로그인이 공유하는 이메일 검증·정규화 규칙입니다."""

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        """대소문자만 다른 이메일이 별도 계정으로 저장되지 않게 통일합니다."""
        return str(value).casefold()


class SignupRequest(_EmailRequest):
    """Service 호출 전에 이메일 형식과 가입용 비밀번호 길이를 검증합니다."""

    password: str = Field(min_length=8, max_length=128)


class LoginRequest(_EmailRequest):
    """로그인 입력 형식을 검증하되 가입 당시의 최소 길이는 다시 강제하지 않습니다."""

    # 가입 규칙은 로그인에서 다시 강제하지 않고, 어떤 오답이든 401로 처리합니다.
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    """비밀번호 해시를 제외하고 API가 공개할 사용자 필드만 선언합니다."""

    # SQLAlchemy User 객체의 속성에서 같은 이름의 응답 필드를 읽습니다.
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str


class TokenResponse(BaseModel):
    """클라이언트가 Authorization 헤더에 사용할 Access Token 응답입니다."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"


class ProblemDetail(BaseModel):
    """인증 실패를 일관된 RFC 9457 형식으로 전달하는 오류 응답입니다."""

    type: str
    title: str
    status: int
    detail: str
