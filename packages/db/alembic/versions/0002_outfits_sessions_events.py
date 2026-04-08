from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0002_outfits_sessions_events"
down_revision = "0001_core_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "outfits",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("store_id", sa.String(length=36), sa.ForeignKey("stores.id"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("hero_image_path", sa.Text()),
        sa.Column("summary_tags", sa.JSON(), nullable=False),
        sa.Column("status", sa.Enum("draft", "published", "archived", name="outfitstatus"), nullable=False),
        sa.Column("priority_rank", sa.Integer(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(length=128)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_outfits_store_id", "outfits", ["store_id"])
    op.create_table(
        "outfit_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("outfit_id", sa.String(length=36), sa.ForeignKey("outfits.id"), nullable=False),
        sa.Column("item_id", sa.String(length=36), sa.ForeignKey("items.id"), nullable=False),
        sa.Column("role", sa.Enum("top", "bottom", "outer", name="itemcategory"), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.UniqueConstraint("outfit_id", "role", name="uq_outfit_items_outfit_role"),
    )
    op.create_table(
        "outfit_tags",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("outfit_id", sa.String(length=36), sa.ForeignKey("outfits.id"), nullable=False),
        sa.Column("tag_id", sa.String(length=36), sa.ForeignKey("tags.id"), nullable=False),
        sa.UniqueConstraint("outfit_id", "tag_id", name="uq_outfit_tags_outfit_tag"),
    )
    op.create_table(
        "shopper_sessions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("store_id", sa.String(length=36), sa.ForeignKey("stores.id"), nullable=False),
        sa.Column("channel", sa.Enum("tablet", "qr_web", name="sessionchannel"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_shopper_sessions_store_id", "shopper_sessions", ["store_id"])
    op.create_table(
        "interaction_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("session_id", sa.String(length=36), sa.ForeignKey("shopper_sessions.id"), nullable=False),
        sa.Column("store_id", sa.String(length=36), sa.ForeignKey("stores.id"), nullable=False),
        sa.Column("outfit_id", sa.String(length=36), sa.ForeignKey("outfits.id")),
        sa.Column("item_id", sa.String(length=36), sa.ForeignKey("items.id")),
        sa.Column(
            "event_type",
            sa.Enum(
                "feed_view",
                "filter_apply",
                "outfit_open",
                "location_lookup",
                "interest",
                "rating",
                name="eventtype",
            ),
            nullable=False,
        ),
        sa.Column("event_value", sa.JSON(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_interaction_events_session_id", "interaction_events", ["session_id"])
    op.create_index("ix_interaction_events_store_id", "interaction_events", ["store_id"])
    op.create_index("ix_interaction_events_event_type", "interaction_events", ["event_type"])
    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("source_name", sa.String(length=255), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.Enum("running", "succeeded", "failed", name="ingestionstatus"), nullable=False),
        sa.Column("inserted_count", sa.Integer(), nullable=False),
        sa.Column("updated_count", sa.Integer(), nullable=False),
        sa.Column("downloaded_asset_count", sa.Integer(), nullable=False),
        sa.Column("error_summary", sa.Text()),
    )


def downgrade() -> None:
    op.drop_table("ingestion_runs")
    op.drop_index("ix_interaction_events_event_type", table_name="interaction_events")
    op.drop_index("ix_interaction_events_store_id", table_name="interaction_events")
    op.drop_index("ix_interaction_events_session_id", table_name="interaction_events")
    op.drop_table("interaction_events")
    op.drop_index("ix_shopper_sessions_store_id", table_name="shopper_sessions")
    op.drop_table("shopper_sessions")
    op.drop_table("outfit_tags")
    op.drop_table("outfit_items")
    op.drop_index("ix_outfits_store_id", table_name="outfits")
    op.drop_table("outfits")
