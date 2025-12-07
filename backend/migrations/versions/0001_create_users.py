"""Create the initial users table.

Revision ID: 0001_create_users
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001_create_users"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create user identities."""
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.current_timestamp(),
            nullable=False,
        ),
        sa.UniqueConstraint("email"),
    )


def downgrade() -> None:
    """Remove user identities."""
    op.drop_table("users")