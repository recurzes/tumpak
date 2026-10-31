"""purchase orders and goods receipts

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "purchase_orders",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("tenant_id", sa.BigInteger(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("vendor_id", sa.BigInteger(), sa.ForeignKey("vendors.id"), nullable=False),
        sa.Column("po_number", sa.Text(), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint(
            "tenant_id", "po_number", name="uq_purchase_orders_tenant_id_po_number"
        ),
    )
    op.create_table(
        "po_lines",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "purchase_order_id",
            sa.BigInteger(),
            sa.ForeignKey("purchase_orders.id"),
            nullable=False,
        ),
        sa.Column("line_number", sa.Integer(), nullable=False),
        sa.Column("sku", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 3), nullable=False),
        sa.Column("unit_price", sa.Numeric(14, 4), nullable=False),
        sa.UniqueConstraint(
            "purchase_order_id", "line_number", name="uq_po_lines_purchase_order_id_line_number"
        ),
        sa.UniqueConstraint("purchase_order_id", "sku", name="uq_po_lines_purchase_order_id_sku"),
    )
    op.create_table(
        "goods_receipts",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("tenant_id", sa.BigInteger(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column(
            "purchase_order_id",
            sa.BigInteger(),
            sa.ForeignKey("purchase_orders.id"),
            nullable=False,
        ),
        sa.Column("receipt_number", sa.Text(), nullable=False),
        sa.Column("received_date", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint(
            "tenant_id", "receipt_number", name="uq_goods_receipts_tenant_id_receipt_number"
        ),
    )
    op.create_index("ix_goods_receipts_purchase_order_id", "goods_receipts", ["purchase_order_id"])
    op.create_table(
        "grn_lines",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "goods_receipt_id", sa.BigInteger(), sa.ForeignKey("goods_receipts.id"), nullable=False
        ),
        sa.Column("po_line_id", sa.BigInteger(), sa.ForeignKey("po_lines.id"), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 3), nullable=False),
        sa.UniqueConstraint(
            "goods_receipt_id", "po_line_id", name="uq_grn_lines_goods_receipt_id_po_line_id"
        ),
    )


def downgrade() -> None:
    op.drop_table("grn_lines")
    op.drop_table("goods_receipts")
    op.drop_table("po_lines")
    op.drop_table("purchase_orders")
