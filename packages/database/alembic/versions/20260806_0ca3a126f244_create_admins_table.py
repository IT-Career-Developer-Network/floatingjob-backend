"""create admins table

Revision ID: 0ca3a126f244
Revises: 70e55a581a0c
Create Date: 2026-08-06 11:59:45.784129

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0ca3a126f244"
down_revision = "70e55a581a0c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "admins",
        # id는 애플리케이션이 uuid v7을 생성해 넣습니다 (server default 없음).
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
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.UniqueConstraint("email", name="uq_admins_email"),
    )


def downgrade() -> None:
    op.drop_table("admins")
