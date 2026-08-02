"""DB 엔진과 세션 관리 (백엔드 선택 규칙은 docs/conventions.md 참조)."""

import os
from collections.abc import Generator
from contextlib import contextmanager

from aurora_dsql_sqlalchemy import create_dsql_engine
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def _require_env(name: str) -> str:
    """비어 있지 않은 환경 변수 값"""
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is not set.")
    return value


def _create_engine() -> Engine:
    backend = _require_env("DB_BACKEND")
    if backend == "dsql":
        # create_dsql_engine에 타입 힌트가 없어 Engine으로 받아 반환합니다.
        engine: Engine = create_dsql_engine(
            host=_require_env("DSQL_ENDPOINT"),
            user=_require_env("DSQL_USER"),
            driver="psycopg",
        )
        return engine
    if backend == "postgres":
        return create_engine(_require_env("DATABASE_URL"))
    raise RuntimeError(f"Unknown DB_BACKEND {backend!r}. Use 'dsql' or 'postgres'.")


def get_engine() -> Engine:
    """엔진을 지연 생성해 Lambda 컨테이너 수명 동안 재사용합니다."""
    global _engine
    if _engine is None:
        _engine = _create_engine()
    return _engine


def _get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _session_factory


@contextmanager
def session_scope() -> Generator[Session]:
    session = _get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
