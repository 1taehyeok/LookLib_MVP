from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from looklib_db.enums import EventType, ItemCategory, OutfitStatus, SessionChannel, TagKind
from looklib_db.models import InteractionEvent, Item, Outfit, OutfitItem, OutfitTag, ShopperSession
from looklib_db.repository import ensure_default_store, get_or_create_tag

from .errors import AppError


def get_item_or_404(session: Session, item_id: str) -> Item:
    item = session.execute(
        select(Item).options(joinedload(Item.tags), joinedload(Item.status_entry)).where(Item.id == item_id)
    ).unique().scalar_one_or_none()
    if item is None:
        raise AppError(status_code=404, code="item_not_found", message=f"Item {item_id} not found")
    return item


def get_outfit_or_404(session: Session, outfit_id: str) -> Outfit:
    outfit = session.execute(
        select(Outfit)
        .options(joinedload(Outfit.items).joinedload(OutfitItem.item), joinedload(Outfit.tags).joinedload(OutfitTag.tag))
        .where(Outfit.id == outfit_id)
    ).unique().scalar_one_or_none()
    if outfit is None:
        raise AppError(status_code=404, code="outfit_not_found", message=f"Outfit {outfit_id} not found")
    return outfit


def upsert_outfit(
    session: Session,
    *,
    title: str,
    top_item_id: str,
    bottom_item_id: str,
    outer_item_id: str | None,
    hero_image_path: str | None,
    summary_tags: list[str],
    status: str,
    priority_rank: int,
    metadata: dict,
    existing_outfit: Outfit | None = None,
) -> Outfit:
    top = get_item_or_404(session, top_item_id)
    bottom = get_item_or_404(session, bottom_item_id)
    outer = get_item_or_404(session, outer_item_id) if outer_item_id else None
    if top.category != ItemCategory.TOP or bottom.category != ItemCategory.BOTTOM:
        raise AppError(status_code=422, code="invalid_outfit_shape", message="Outfit requires one top and one bottom")
    if outer is not None and outer.category != ItemCategory.OUTER:
        raise AppError(status_code=422, code="invalid_outfit_shape", message="Outer item must be category outer")

    store = ensure_default_store(session)
    outfit = existing_outfit or Outfit(store_id=store.id, created_by="admin")
    outfit.title = title
    outfit.hero_image_path = hero_image_path or top.local_image_path or top.source_image_url
    outfit.summary_tags = summary_tags
    outfit.status = OutfitStatus(status)
    outfit.priority_rank = priority_rank
    outfit.metadata_json = metadata
    outfit.published_at = datetime.now(timezone.utc) if outfit.status == OutfitStatus.PUBLISHED else None
    session.add(outfit)
    session.flush()

    outfit.items.clear()
    outfit.tags.clear()
    session.flush()

    session.add_all(
        [
            OutfitItem(outfit_id=outfit.id, item_id=top.id, role=ItemCategory.TOP, sort_order=1),
            OutfitItem(outfit_id=outfit.id, item_id=bottom.id, role=ItemCategory.BOTTOM, sort_order=2),
        ]
    )
    if outer is not None:
        session.add(OutfitItem(outfit_id=outfit.id, item_id=outer.id, role=ItemCategory.OUTER, sort_order=3))

    linked_tag_ids: set[str] = set()
    for item in [top, bottom] + ([outer] if outer is not None else []):
        for link in item.tags[:2]:
            if link.tag_id not in linked_tag_ids:
                session.add(OutfitTag(outfit_id=outfit.id, tag_id=link.tag_id))
                linked_tag_ids.add(link.tag_id)
    for tag_label in summary_tags:
        tag = get_or_create_tag(session, kind=TagKind.MOOD, slug=tag_label.lower(), label=tag_label)
        if tag.id not in linked_tag_ids:
            session.add(OutfitTag(outfit_id=outfit.id, tag_id=tag.id))
            linked_tag_ids.add(tag.id)
    session.commit()
    session.refresh(outfit)
    return get_outfit_or_404(session, outfit.id)


def create_session(session: Session, channel: str) -> ShopperSession:
    store = ensure_default_store(session)
    shopper_session = ShopperSession(store_id=store.id, channel=SessionChannel(channel))
    session.add(shopper_session)
    session.commit()
    session.refresh(shopper_session)
    return shopper_session


def create_event(
    session: Session,
    *,
    session_id: str,
    event_type: str,
    outfit_id: str | None,
    item_id: str | None,
    event_value: dict,
) -> InteractionEvent:
    shopper_session = session.execute(select(ShopperSession).where(ShopperSession.id == session_id)).scalar_one_or_none()
    if shopper_session is None:
        raise AppError(status_code=404, code="session_not_found", message=f"Session {session_id} not found")
    event = InteractionEvent(
        session_id=session_id,
        store_id=shopper_session.store_id,
        outfit_id=outfit_id,
        item_id=item_id,
        event_type=EventType(event_type),
        event_value=event_value,
    )
    session.add(event)
    session.commit()
    session.refresh(event)
    return event
