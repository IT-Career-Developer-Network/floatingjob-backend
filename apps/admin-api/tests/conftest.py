import os
from collections.abc import Generator

# database.session이 지연 생성한 엔진을 재사용하므로, 첫 import 전에 설정합니다.
os.environ.setdefault("DB_BACKEND", "postgres")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5433/floatingjob",
)

import pytest
from sqlalchemy import text

from database.session import get_engine


@pytest.fixture(autouse=True)
def _clean_admin_tables() -> Generator[None]:
    engine = get_engine()
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM admin_sessions"))
        connection.execute(text("DELETE FROM admins"))
    yield
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM admin_sessions"))
        connection.execute(text("DELETE FROM admins"))
