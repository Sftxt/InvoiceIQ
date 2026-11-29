"""add authentication and invoice ownership

Revision ID: 20261129_05
Revises: 20261129_04
Create Date: 2026-11-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261129_05"
down_revision: Union[str, None] = "20261129_04"
branch_labels: Union[str, Sequence[str], None] = None
dependencies: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    with op.batch_alter_table("invoices") as batch:
        batch.add_column(sa.Column("user_id", sa.String(length=36), nullable=True))
        batch.create_index("ix_invoices_user_id", ["user_id"])
        batch.create_foreign_key("fk_invoices_user_id", "users", ["user_id"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("invoices") as batch:
        batch.drop_constraint("fk_invoices_user_id", type_="foreignkey")
        batch.drop_index("ix_invoices_user_id")
        batch.drop_column("user_id")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
