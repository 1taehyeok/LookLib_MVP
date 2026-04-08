from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0003_pos_purchases"
down_revision = "0002_outfits_sessions_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pos_purchase_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("store_id", sa.String(length=36), sa.ForeignKey("stores.id"), nullable=False),
        sa.Column("source_receipt_id", sa.String(length=128)),
        sa.Column("item_id", sa.String(length=36), sa.ForeignKey("items.id")),
        sa.Column("source_item_id", sa.String(length=64)),
        sa.Column("purchased_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_pos_purchase_events_store_id", "pos_purchase_events", ["store_id"])
    op.create_index("ix_pos_purchase_events_item_id", "pos_purchase_events", ["item_id"])
    op.create_index("ix_pos_purchase_events_source_item_id", "pos_purchase_events", ["source_item_id"])


def downgrade() -> None:
    op.drop_index("ix_pos_purchase_events_source_item_id", table_name="pos_purchase_events")
    op.drop_index("ix_pos_purchase_events_item_id", table_name="pos_purchase_events")
    op.drop_index("ix_pos_purchase_events_store_id", table_name="pos_purchase_events")
    op.drop_table("pos_purchase_events")
