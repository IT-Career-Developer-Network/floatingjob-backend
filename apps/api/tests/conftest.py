import os
from collections.abc import Generator

# database.session은 처음 사용할 때 환경변수로 엔진을 만들고 재사용하므로,
# 모듈을 import하기 전에 테스트용 PostgreSQL과 JWT 키를 지정해야 합니다.
os.environ.setdefault("DB_BACKEND", "postgres")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5433/floatingjob",
)
os.environ.setdefault("AUTH_JWT_SECRET", "test-only-secret-that-is-at-least-32-chars")

import pytest
from aws_lambda_powertools.utilities.typing import LambdaContext
from sqlalchemy import text

from database.session import get_engine


@pytest.fixture
def context() -> LambdaContext:
    """Lambda handler 테스트에 필요한 실행환경 정보를 흉내 냅니다."""
    ctx = LambdaContext()
    ctx._function_name = "api-test"
    ctx._memory_limit_in_mb = 512
    ctx._invoked_function_arn = "arn:aws:lambda:ap-northeast-2:123456789012:function:api-test"
    ctx._aws_request_id = "5f8e9c1b-0000-4000-8000-000000000000"
    return ctx


@pytest.fixture
def clean_users() -> Generator[None]:
    """인증 테스트끼리 사용자 데이터가 영향을 주지 않도록 전후에 비웁니다.

    autouse로 두면 DB가 필요 없는 health 테스트까지 PostgreSQL에 의존하므로,
    인증 테스트가 이 fixture를 명시적으로 요청할 때만 실행합니다.
    """
    engine = get_engine()
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM users"))
    yield
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM users"))
