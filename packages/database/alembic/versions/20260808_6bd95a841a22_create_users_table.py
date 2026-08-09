"""create users table

Revision ID: 6bd95a841a22
Revises: 70e55a581a0c
Create Date: 2026-08-08
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "6bd95a841a22"
# Alembic은 이 값을 따라 이전 변경부터 순서대로 적용합니다. PR #6 병합 후에는
# 관리자 인증의 최종 revision 뒤로 연결해 Migration head가 하나가 되게 해야 합니다.
down_revision = "70e55a581a0c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """alembic upgrade 실행 시 실제 DB에 users 테이블을 생성합니다."""
    # Aurora DSQL의 트랜잭션당 DDL 제약에 맞춰 이 revision은 테이블 하나만 생성합니다.
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("email", sa.String(length=320), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
    )


def downgrade() -> None:
    """이 revision을 되돌릴 때 users 테이블을 제거합니다."""
    op.drop_table("users")
