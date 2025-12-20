"""Add registration credentials and roles without invalidating existing rows."""

import sqlalchemy as sa
from alembic import op

revision = "0002_registration"
down_revision = "0001_create_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Existing users retain a null credential and receive the user role."""
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("password_hash", sa.String(255), nullable=True))
        batch.add_column(
            sa.Column("role", sa.String(16), nullable=False, server_default=sa.text("'user'"))
        )
        batch.create_check_constraint("ck_users_role", "role IN ('user', 'admin')")


def downgrade() -> None:
    """Remove the registration fields while retaining existing identities."""
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("ck_users_role", type_="check")
        batch.drop_column("role")
        batch.drop_column("password_hash")