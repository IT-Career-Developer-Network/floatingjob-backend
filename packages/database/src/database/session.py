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
    """필수 환경 변수가 없으면 잘못된 DB 설정으로 실행되지 않게 중단합니다."""
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is not set.")
    return value


def _create_engine() -> Engine:
    """환경 설정에 따라 Aurora DSQL 또는 PostgreSQL 연결 엔진을 만듭니다."""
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
    """동일한 엔진을 사용하는 세션 생성기를 만들어 재사용합니다."""
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _session_factory


@contextmanager
def session_scope() -> Generator[Session]:
    """세션의 commit, rollback, close를 빠짐없이 처리하는 작업 범위입니다."""
    session_factory = _get_session_factory()
    session = session_factory()
    try:
        # 호출한 쪽에서 이 세션으로 여러 DB 작업을 하나의 트랜잭션으로 묶습니다.
        yield session
        session.commit()
    except Exception:
        # 중간 작업이 실패하면 일부 변경만 저장되지 않도록 모두 되돌립니다.
        session.rollback()
        raise
    finally:
        # 성공과 실패 여부와 관계없이 연결 자원을 세션에 남겨두지 않습니다.
        session.close()
