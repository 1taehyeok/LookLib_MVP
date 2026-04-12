from __future__ import annotations

import hashlib

from alembic import op
import sqlalchemy as sa


revision = "0004_builder_item_fields"
down_revision = "0003_pos_purchases"
branch_labels = None
depends_on = None

SUB_CATEGORY_LABELS = {
    "tshirt": "T-Shirt",
    "cotton_pants": "Cotton Pants",
}


def _display_label(raw: str) -> str:
    normalized = str(raw or "").strip().lower()
    if not normalized:
        return ""
    if normalized in SUB_CATEGORY_LABELS:
        return SUB_CATEGORY_LABELS[normalized]
    return normalized.replace("_", " ").replace("-", " ").title()


def _derive_item_operating_name(*, sub_category: str, gender: str, fit: str, color_tone: str) -> str:
    parts = [
        _display_label(gender),
        _display_label(fit),
        _display_label(color_tone),
        _display_label(sub_category),
    ]
    return " ".join(part for part in parts if part)


def _derive_stock_count(source_item_id: str) -> int:
    digest = hashlib.sha256(str(source_item_id or "").strip().encode("utf-8")).digest()
    return digest[0] % 12 + 1


def upgrade() -> None:
    with op.batch_alter_table("items") as batch_op:
        batch_op.add_column(sa.Column("operating_name", sa.String(length=255), nullable=True))

    with op.batch_alter_table("store_item_statuses") as batch_op:
        batch_op.add_column(sa.Column("stock_count", sa.Integer(), nullable=False, server_default="0"))

    connection = op.get_bind()
    items = sa.table(
        "items",
        sa.column("id", sa.String(length=36)),
        sa.column("source_item_id", sa.String(length=64)),
        sa.column("sub_category", sa.String(length=128)),
        sa.column("gender", sa.String(length=32)),
        sa.column("fit", sa.String(length=128)),
        sa.column("color_tone", sa.String(length=128)),
        sa.column("operating_name", sa.String(length=255)),
    )
    statuses = sa.table(
        "store_item_statuses",
        sa.column("item_id", sa.String(length=36)),
        sa.column("stock_count", sa.Integer()),
    )

    rows = connection.execute(
        sa.select(
            items.c.id,
            items.c.source_item_id,
            items.c.sub_category,
            items.c.gender,
            items.c.fit,
            items.c.color_tone,
        )
    ).mappings()

    for row in rows:
        connection.execute(
            sa.update(items)
            .where(items.c.id == row["id"])
            .values(
                operating_name=_derive_item_operating_name(
                    sub_category=row["sub_category"],
                    gender=row["gender"],
                    fit=row["fit"],
                    color_tone=row["color_tone"],
                )
            )
        )
        connection.execute(
            sa.update(statuses)
            .where(statuses.c.item_id == row["id"])
            .values(stock_count=_derive_stock_count(row["source_item_id"]))
        )

    with op.batch_alter_table("items") as batch_op:
        batch_op.alter_column("operating_name", existing_type=sa.String(length=255), nullable=False)

    with op.batch_alter_table("store_item_statuses") as batch_op:
        batch_op.alter_column("stock_count", existing_type=sa.Integer(), server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("store_item_statuses") as batch_op:
        batch_op.drop_column("stock_count")

    with op.batch_alter_table("items") as batch_op:
        batch_op.drop_column("operating_name")
