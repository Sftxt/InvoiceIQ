"""add fields for LLM invoice extraction

Revision ID: 20261128_03
Revises: 20261127_02
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261128_03"
down_revision: Union[str, None] = "20261127_02"
branch_labels: Union[str, Sequence[str], None] = None
dependencies: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("invoices") as batch:
        batch.add_column(sa.Column("due_date", sa.Date(), nullable=True))
        batch.add_column(sa.Column("supplier_address", sa.Text(), nullable=True))
        batch.add_column(sa.Column("supplier_email", sa.String(length=255), nullable=True))
        batch.add_column(sa.Column("customer_address", sa.Text(), nullable=True))
        batch.add_column(sa.Column("discount", sa.Numeric(precision=14, scale=4), nullable=True))
        batch.add_column(sa.Column("payment_terms", sa.Text(), nullable=True))

    with op.batch_alter_table("invoice_line_items") as batch:
        batch.add_column(sa.Column("tax_rate", sa.Numeric(precision=14, scale=4), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("invoice_line_items") as batch:
        batch.drop_column("tax_rate")

    with op.batch_alter_table("invoices") as batch:
        batch.drop_column("payment_terms")
        batch.drop_column("discount")
        batch.drop_column("customer_address")
        batch.drop_column("supplier_email")
        batch.drop_column("supplier_address")
        batch.drop_column("due_date")
