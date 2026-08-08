"""add totp columns to admins

Revision ID: 4028b8ec5b6c
Revises: f6445e95bcb4
Create Date: 2026-08-08 15:02:00.100853

"""

from alembic import op

revision = "4028b8ec5b6c"
down_revision = "f6445e95bcb4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # DSQL은 트랜잭션당 DDL 1개만 허용하므로, 두 컬럼을 ALTER TABLE 한 문장으로 묶습니다.
    op.execute(
        "ALTER TABLE admins "
        "ADD COLUMN totp_secret VARCHAR(64), "
        "ADD COLUMN totp_enabled BOOLEAN NOT NULL DEFAULT FALSE"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE admins DROP COLUMN totp_secret, DROP COLUMN totp_enabled")
