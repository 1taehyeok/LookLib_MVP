from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0001_core_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stores",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("status", sa.Enum("active", "inactive", name="storestatus"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("store_id", sa.String(length=36), sa.ForeignKey("stores.id"), nullable=False),
        sa.Column("source_item_id", sa.String(length=64), nullable=False),
        sa.Column("category", sa.Enum("top", "bottom", "outer", name="itemcategory"), nullable=False),
        sa.Column("sub_category", sa.String(length=128), nullable=False),
        sa.Column("gender", sa.Enum("male", "female", "unisex", name="gender"), nullable=False),
        sa.Column("fit", sa.String(length=128), nullable=False),
        sa.Column("color_tone", sa.String(length=128), nullable=False),
        sa.Column("source_image_url", sa.Text(), nullable=False),
        sa.Column("local_image_path", sa.Text()),
        sa.Column("image_download_status", sa.Enum("pending", "downloaded", "failed", name="imagedownloadstatus"), nullable=False),
        sa.Column("downloaded_at", sa.DateTime(timezone=True)),
        sa.Column("temperature_min_c", sa.Integer(), nullable=False),
        sa.Column("temperature_max_c", sa.Integer(), nullable=False),
        sa.Column("season_bucket", sa.String(length=64), nullable=False),
        sa.Column("display_zone", sa.String(length=64)),
        sa.Column("display_rack", sa.String(length=64)),
        sa.Column("display_note", sa.Text()),
        sa.Column("manual_metadata", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("source_row_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("store_id", "source_item_id", name="uq_items_store_source_item_id"),
        sa.UniqueConstraint("store_id", "source_row_hash", name="uq_items_store_source_row_hash"),
    )
    op.create_index("ix_items_store_id", "items", ["store_id"])
    op.create_table(
        "tags",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("kind", sa.Enum("mood", "tpo", name="tagkind"), nullable=False),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("label", sa.String(length=128), nullable=False),
        sa.UniqueConstraint("kind", "slug", name="uq_tags_kind_slug"),
    )
    op.create_index("ix_tags_kind", "tags", ["kind"])
    op.create_table(
        "item_tags",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("item_id", sa.String(length=36), sa.ForeignKey("items.id"), nullable=False),
        sa.Column("tag_id", sa.String(length=36), sa.ForeignKey("tags.id"), nullable=False),
        sa.UniqueConstraint("item_id", "tag_id", name="uq_item_tags_item_tag"),
    )
    op.create_table(
        "store_item_statuses",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("item_id", sa.String(length=36), sa.ForeignKey("items.id"), nullable=False),
        sa.Column("availability_status", sa.Enum("available", "low", "out", name="availabilitystatus"), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("item_id"),
    )


def downgrade() -> None:
    op.drop_table("store_item_statuses")
    op.drop_table("item_tags")
    op.drop_index("ix_tags_kind", table_name="tags")
    op.drop_table("tags")
    op.drop_index("ix_items_store_id", table_name="items")
    op.drop_table("items")
    op.drop_table("stores")
