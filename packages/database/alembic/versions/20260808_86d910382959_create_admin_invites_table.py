"""create admin invites table

Revision ID: 86d910382959
Revises: 4028b8ec5b6c
Create Date: 2026-08-08 15:02:00.427181

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "86d910382959"
down_revision = "4028b8ec5b6c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "admin_invites",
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
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("invited_by_admin_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["invited_by_admin_id"], ["admins.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash", name="uq_admin_invites_token_hash"),
    )


def downgrade() -> None:
    op.drop_table("admin_invites")
