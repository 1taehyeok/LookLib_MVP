from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import distinct, select
from sqlalchemy.orm import Session

from looklib_db.enums import TagKind
from looklib_db.models import Item, Tag
from looklib_db.repository import list_outfits_query

from ..deps import get_db
from ..schemas import EventCreateRequest, TabletSessionRequest
from ..serializers import serialize_outfit
from ..services import create_event, create_session, get_item_or_404, get_outfit_or_404

router = APIRouter(prefix="/tablet")


@router.post("/session/start")
def start_session(payload: TabletSessionRequest, db: Session = Depends(get_db)) -> dict:
    shopper_session = create_session(db, payload.channel)
    return {"sessionId": shopper_session.id, "channel": shopper_session.channel.value}


@router.get("/outfits")
def tablet_outfits(
    mood: list[str] = Query(default=[]),
    tpo: list[str] = Query(default=[]),
    db: Session = Depends(get_db),
) -> dict:
    outfits = db.execute(list_outfits_query(published_only=True)).unique().scalars().all()
    selected = []
    for outfit in outfits:
        tag_slugs = {tag["slug"] for tag in serialize_outfit(outfit)["tags"]}
        if mood and not any(value in tag_slugs for value in mood):
            continue
        if tpo and not any(value in tag_slugs for value in tpo):
            continue
        selected.append(serialize_outfit(outfit))
    return {"outfits": selected}


@router.get("/outfits/{outfit_id}")
def tablet_outfit_detail(outfit_id: str, db: Session = Depends(get_db)) -> dict:
    outfit = get_outfit_or_404(db, outfit_id)
    return serialize_outfit(outfit)


@router.get("/items/{item_id}/location")
def tablet_item_location(item_id: str, db: Session = Depends(get_db)) -> dict:
    item = get_item_or_404(db, item_id)
    return {
        "itemId": item.id,
        "displayZone": item.display_zone,
        "displayRack": item.display_rack,
        "displayNote": item.display_note,
    }


@router.get("/filters")
def tablet_filters(db: Session = Depends(get_db)) -> dict:
    mood_tags = db.execute(select(Tag).where(Tag.kind == TagKind.MOOD).order_by(Tag.label)).scalars().all()
    tpo_tags = db.execute(select(Tag).where(Tag.kind == TagKind.TPO).order_by(Tag.label)).scalars().all()
    categories = db.execute(select(distinct(Item.category))).scalars().all()
    return {
        "moods": [{"id": tag.id, "slug": tag.slug, "label": tag.label, "kind": "mood"} for tag in mood_tags],
        "tpos": [{"id": tag.id, "slug": tag.slug, "label": tag.label, "kind": "tpo"} for tag in tpo_tags],
        "categories": [getattr(category, "value", category) for category in categories],
    }


@router.post("/events")
def tablet_event(payload: EventCreateRequest, db: Session = Depends(get_db)) -> dict:
    event = create_event(db, **payload.model_dump())
    return {"eventId": event.id, "eventType": event.event_type.value}
