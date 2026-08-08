"""drop admin_sessions fk

Revision ID: b9dca970b6d9
Revises: 86d910382959
Create Date: 2026-08-08 17:34:14.965946

"""

from alembic import op

revision = "b9dca970b6d9"
down_revision = "86d910382959"
branch_labels = None
depends_on = None

# DSQL 같은 분산 DB는 참조 무결성 검사 비용이 크고, DB 버전업·클라우드 마이그레이션
# 시 FK 제약이 실패 원인이 되는 경우가 많아 FK를 두지 않기로 했습니다
# (docs/decisions 참조 예정). admin_id는 애플리케이션 레벨에서 무결성을 보장합니다.


def upgrade() -> None:
    op.execute("ALTER TABLE admin_sessions DROP CONSTRAINT admin_sessions_admin_id_fkey")


def downgrade() -> None:
    op.execute(
        "ALTER TABLE admin_sessions "
        "ADD CONSTRAINT admin_sessions_admin_id_fkey "
        "FOREIGN KEY (admin_id) REFERENCES admins(id) ON DELETE CASCADE"
    )
