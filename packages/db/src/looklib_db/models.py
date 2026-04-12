from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base
from .enums import (
    AvailabilityStatus,
    EventType,
    Gender,
    ImageDownloadStatus,
    IngestionStatus,
    ItemCategory,
    OutfitStatus,
    SessionChannel,
    StoreStatus,
    TagKind,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def make_id() -> str:
    return str(uuid4())


def enum_column(enum_cls: type, name: str) -> Enum:
    return Enum(enum_cls, name=name, values_callable=lambda members: [member.value for member in members])


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[StoreStatus] = mapped_column(enum_column(StoreStatus, "storestatus"), nullable=False, default=StoreStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    items: Mapped[list["Item"]] = relationship(back_populates="store")
    outfits: Mapped[list["Outfit"]] = relationship(back_populates="store")


class ItemTag(Base):
    __tablename__ = "item_tags"
    __table_args__ = (UniqueConstraint("item_id", "tag_id", name="uq_item_tags_item_tag"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    item_id: Mapped[str] = mapped_column(ForeignKey("items.id"), nullable=False)
    tag_id: Mapped[str] = mapped_column(ForeignKey("tags.id"), nullable=False)

    item: Mapped["Item"] = relationship(back_populates="tags")
    tag: Mapped["Tag"] = relationship(back_populates="item_links")


class OutfitTag(Base):
    __tablename__ = "outfit_tags"
    __table_args__ = (UniqueConstraint("outfit_id", "tag_id", name="uq_outfit_tags_outfit_tag"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    outfit_id: Mapped[str] = mapped_column(ForeignKey("outfits.id"), nullable=False)
    tag_id: Mapped[str] = mapped_column(ForeignKey("tags.id"), nullable=False)

    outfit: Mapped["Outfit"] = relationship(back_populates="tags")
    tag: Mapped["Tag"] = relationship(back_populates="outfit_links")


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (
        UniqueConstraint("store_id", "source_item_id", name="uq_items_store_source_item_id"),
        UniqueConstraint("store_id", "source_row_hash", name="uq_items_store_source_row_hash"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("stores.id"), nullable=False, index=True)
    source_item_id: Mapped[str] = mapped_column(String(64), nullable=False)
    operating_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[ItemCategory] = mapped_column(enum_column(ItemCategory, "itemcategory"), nullable=False)
    sub_category: Mapped[str] = mapped_column(String(128), nullable=False)
    gender: Mapped[Gender] = mapped_column(enum_column(Gender, "gender"), nullable=False)
    fit: Mapped[str] = mapped_column(String(128), nullable=False)
    color_tone: Mapped[str] = mapped_column(String(128), nullable=False)
    source_image_url: Mapped[str] = mapped_column(Text, nullable=False)
    local_image_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_download_status: Mapped[ImageDownloadStatus] = mapped_column(
        enum_column(ImageDownloadStatus, "imagedownloadstatus"), nullable=False, default=ImageDownloadStatus.PENDING
    )
    downloaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    temperature_min_c: Mapped[int] = mapped_column(Integer, nullable=False)
    temperature_max_c: Mapped[int] = mapped_column(Integer, nullable=False)
    season_bucket: Mapped[str] = mapped_column(String(64), nullable=False)
    display_zone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    display_rack: Mapped[str | None] = mapped_column(String(64), nullable=True)
    display_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    manual_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_row_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    store: Mapped[Store] = relationship(back_populates="items")
    tags: Mapped[list[ItemTag]] = relationship(back_populates="item", cascade="all, delete-orphan")
    outfit_links: Mapped[list["OutfitItem"]] = relationship(back_populates="item")
    status_entry: Mapped["StoreItemStatus | None"] = relationship(
        back_populates="item", cascade="all, delete-orphan", uselist=False
    )


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (UniqueConstraint("kind", "slug", name="uq_tags_kind_slug"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    kind: Mapped[TagKind] = mapped_column(enum_column(TagKind, "tagkind"), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(128), nullable=False)
    label: Mapped[str] = mapped_column(String(128), nullable=False)

    item_links: Mapped[list[ItemTag]] = relationship(back_populates="tag", cascade="all, delete-orphan")
    outfit_links: Mapped[list[OutfitTag]] = relationship(back_populates="tag", cascade="all, delete-orphan")


class Outfit(Base):
    __tablename__ = "outfits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("stores.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    hero_image_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[OutfitStatus] = mapped_column(enum_column(OutfitStatus, "outfitstatus"), nullable=False, default=OutfitStatus.DRAFT)
    priority_rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, nullable=False, default=dict)
    created_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    store: Mapped[Store] = relationship(back_populates="outfits")
    items: Mapped[list["OutfitItem"]] = relationship(back_populates="outfit", cascade="all, delete-orphan")
    tags: Mapped[list[OutfitTag]] = relationship(back_populates="outfit", cascade="all, delete-orphan")


class OutfitItem(Base):
    __tablename__ = "outfit_items"
    __table_args__ = (UniqueConstraint("outfit_id", "role", name="uq_outfit_items_outfit_role"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    outfit_id: Mapped[str] = mapped_column(ForeignKey("outfits.id"), nullable=False)
    item_id: Mapped[str] = mapped_column(ForeignKey("items.id"), nullable=False)
    role: Mapped[ItemCategory] = mapped_column(enum_column(ItemCategory, "itemcategory"), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    outfit: Mapped[Outfit] = relationship(back_populates="items")
    item: Mapped[Item] = relationship(back_populates="outfit_links")


class StoreItemStatus(Base):
    __tablename__ = "store_item_statuses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    item_id: Mapped[str] = mapped_column(ForeignKey("items.id"), nullable=False, unique=True)
    availability_status: Mapped[AvailabilityStatus] = mapped_column(
        enum_column(AvailabilityStatus, "availabilitystatus"), nullable=False, default=AvailabilityStatus.AVAILABLE
    )
    stock_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    item: Mapped[Item] = relationship(back_populates="status_entry")


class ShopperSession(Base):
    __tablename__ = "shopper_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("stores.id"), nullable=False, index=True)
    channel: Mapped[SessionChannel] = mapped_column(enum_column(SessionChannel, "sessionchannel"), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class InteractionEvent(Base):
    __tablename__ = "interaction_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("shopper_sessions.id"), nullable=False, index=True)
    store_id: Mapped[str] = mapped_column(ForeignKey("stores.id"), nullable=False, index=True)
    outfit_id: Mapped[str | None] = mapped_column(ForeignKey("outfits.id"), nullable=True)
    item_id: Mapped[str | None] = mapped_column(ForeignKey("items.id"), nullable=True)
    event_type: Mapped[EventType] = mapped_column(enum_column(EventType, "eventtype"), nullable=False, index=True)
    event_value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class PosPurchaseEvent(Base):
    __tablename__ = "pos_purchase_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("stores.id"), nullable=False, index=True)
    source_receipt_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    item_id: Mapped[str | None] = mapped_column(ForeignKey("items.id"), nullable=True, index=True)
    source_item_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    purchased_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    source_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=make_id)
    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[IngestionStatus] = mapped_column(
        enum_column(IngestionStatus, "ingestionstatus"), nullable=False, default=IngestionStatus.RUNNING
    )
    inserted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    downloaded_asset_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
