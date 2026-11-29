"""add invoice audit history and approval timestamp

Revision ID: 20261129_04
Revises: 20261128_03
Create Date: 2026-11-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261129_04"
down_revision: Union[str, None] = "20261128_03"
branch_labels: Union[str, Sequence[str], None] = None
dependencies: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("invoices") as batch:
        batch.add_column(sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "invoice_audit_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("invoice_id", sa.String(length=36), nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("previous_values", sa.JSON(), nullable=False),
        sa.Column("updated_values", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_invoice_audit_events_invoice_id", "invoice_audit_events", ["invoice_id"])


def downgrade() -> None:
    op.drop_index("ix_invoice_audit_events_invoice_id", table_name="invoice_audit_events")
    op.drop_table("invoice_audit_events")
    with op.batch_alter_table("invoices") as batch:
        batch.drop_column("approved_at")
