from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from looklib_db.repository import list_items_query, list_outfits_query

from ..deps import get_db
from ..serializers import serialize_item, serialize_outfit

router = APIRouter()


@router.get("/items")
def list_items(db: Session = Depends(get_db)) -> dict:
    items = db.execute(list_items_query()).unique().scalars().all()
    return {"items": [serialize_item(item) for item in items]}


@router.get("/outfits")
def list_outfits(db: Session = Depends(get_db)) -> dict:
    outfits = db.execute(list_outfits_query(published_only=True)).unique().scalars().all()
    return {"outfits": [serialize_outfit(outfit) for outfit in outfits]}
