"""drop admin_invites fk

Revision ID: d0f582e5195a
Revises: b9dca970b6d9
Create Date: 2026-08-08 17:34:15.305456

"""

from alembic import op

revision = "d0f582e5195a"
down_revision = "b9dca970b6d9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE admin_invites DROP CONSTRAINT admin_invites_invited_by_admin_id_fkey")


def downgrade() -> None:
    op.execute(
        "ALTER TABLE admin_invites "
        "ADD CONSTRAINT admin_invites_invited_by_admin_id_fkey "
        "FOREIGN KEY (invited_by_admin_id) REFERENCES admins(id) ON DELETE CASCADE"
    )
