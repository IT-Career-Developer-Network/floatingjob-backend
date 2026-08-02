from pathlib import Path

from alembic import context
from dotenv import load_dotenv

import database.entities  # noqa: F401  # entity import가 Base.metadata 등록
from database.base import Base
from database.session import get_engine

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PACKAGE_ROOT / ".env")

target_metadata = Base.metadata


def run_migrations_online() -> None:
    engine = get_engine()
    with engine.connect() as connection:
        # DSQL 제약(트랜잭션당 DDL 1개) 때문에 AUTOCOMMIT으로 실행합니다.
        # 롤백이 없으므로 리비전은 작게. 상세: docs/conventions.md
        connection = connection.execution_options(isolation_level="AUTOCOMMIT")
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError("offline 모드(--sql)는 지원하지 않습니다. DB에 직접 연결해 실행하세요.")

run_migrations_online()
