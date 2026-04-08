from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from looklib_db.config import get_settings
from looklib_db.enums import AvailabilityStatus, OutfitStatus
from looklib_db.models import Outfit, StoreItemStatus
from looklib_db.repository import build_insights_summary, import_catalog, list_items_query, list_outfits_query

from ..deps import get_db, require_admin
from ..errors import AppError
from ..schemas import (
    ItemLocationPatchRequest,
    ItemPatchRequest,
    ItemStatusPatchRequest,
    LoginRequest,
    OutfitUpsertRequest,
    ReorderRequest,
)
from ..serializers import serialize_item, serialize_outfit
from ..services import get_item_or_404, get_outfit_or_404, upsert_outfit

router = APIRouter(prefix="/admin")


@router.post("/session/login")
def login(payload: LoginRequest) -> dict:
    settings = get_settings()
    if payload.username != settings.admin_username or payload.password != settings.admin_password:
        raise AppError(status_code=401, code="invalid_credentials", message="Invalid admin credentials")
    return {"token": settings.static_admin_token, "username": settings.admin_username}


@router.post("/session/logout")
def logout(_: str = Depends(require_admin)) -> dict[str, bool]:
    return {"ok": True}


@router.get("/session/me")
def me(username: str = Depends(require_admin)) -> dict[str, str]:
    return {"username": username}


@router.post("/items/import")
def trigger_import(download_images: bool = False, _: str = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    run = import_catalog(db, download_images=download_images)
    return {
        "id": run.id,
        "status": run.status.value,
        "inserted": run.inserted_count,
        "updated": run.updated_count,
        "downloaded": run.downloaded_asset_count,
    }


@router.get("/items")
def admin_items(_: str = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    items = db.execute(list_items_query()).unique().scalars().all()
    return {"items": [serialize_item(item) for item in items]}


@router.patch("/items/{item_id}")
def patch_item(
    item_id: str,
    payload: ItemPatchRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    item = get_item_or_404(db, item_id)
    if payload.display_zone is not None:
        item.display_zone = payload.display_zone
    if payload.display_rack is not None:
        item.display_rack = payload.display_rack
    if payload.display_note is not None:
        item.display_note = payload.display_note
    if payload.manual_metadata is not None:
        item.manual_metadata = payload.manual_metadata
    if payload.is_active is not None:
        item.is_active = payload.is_active
    db.commit()
    db.refresh(item)
    return serialize_item(get_item_or_404(db, item_id))


@router.patch("/items/{item_id}/status")
def patch_item_status(
    item_id: str,
    payload: ItemStatusPatchRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    item = get_item_or_404(db, item_id)
    status = item.status_entry or StoreItemStatus(item_id=item.id)
    status.availability_status = AvailabilityStatus(payload.availability_status)
    status.note = payload.note
    db.add(status)
    db.commit()
    return serialize_item(get_item_or_404(db, item_id))


@router.patch("/items/{item_id}/location")
def patch_item_location(
    item_id: str,
    payload: ItemLocationPatchRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    item = get_item_or_404(db, item_id)
    item.display_zone = payload.display_zone
    item.display_rack = payload.display_rack
    item.display_note = payload.display_note
    db.commit()
    return serialize_item(get_item_or_404(db, item_id))


@router.get("/outfits")
def admin_outfits(_: str = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    outfits = db.execute(list_outfits_query()).unique().scalars().all()
    return {"outfits": [serialize_outfit(outfit) for outfit in outfits]}


@router.post("/outfits")
def create_outfit(
    payload: OutfitUpsertRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    outfit = upsert_outfit(db, **payload.model_dump())
    return serialize_outfit(outfit)


@router.patch("/outfits/{outfit_id}")
def patch_outfit(
    outfit_id: str,
    payload: OutfitUpsertRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    outfit = get_outfit_or_404(db, outfit_id)
    updated = upsert_outfit(db, existing_outfit=outfit, **payload.model_dump())
    return serialize_outfit(updated)


@router.post("/outfits/{outfit_id}/publish")
def publish_outfit(outfit_id: str, _: str = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    outfit = get_outfit_or_404(db, outfit_id)
    outfit.status = OutfitStatus.PUBLISHED
    db.commit()
    updated = upsert_outfit(
        db,
        existing_outfit=outfit,
        title=outfit.title,
        top_item_id=next(link.item_id for link in outfit.items if link.role.value == "top"),
        bottom_item_id=next(link.item_id for link in outfit.items if link.role.value == "bottom"),
        outer_item_id=next((link.item_id for link in outfit.items if link.role.value == "outer"), None),
        hero_image_path=outfit.hero_image_path,
        summary_tags=outfit.summary_tags,
        status="published",
        priority_rank=outfit.priority_rank,
        metadata=outfit.metadata_json,
    )
    return serialize_outfit(updated)


@router.post("/outfits/{outfit_id}/archive")
def archive_outfit(outfit_id: str, _: str = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    outfit = get_outfit_or_404(db, outfit_id)
    outfit.status = OutfitStatus.ARCHIVED
    db.commit()
    return serialize_outfit(get_outfit_or_404(db, outfit_id))


@router.post("/outfits/reorder")
def reorder_outfits(
    payload: ReorderRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    outfits = db.execute(select(Outfit).where(Outfit.id.in_(payload.outfit_ids))).scalars().all()
    by_id = {outfit.id: outfit for outfit in outfits}
    for idx, outfit_id in enumerate(payload.outfit_ids):
        if outfit_id in by_id:
            by_id[outfit_id].priority_rank = idx + 1
    db.commit()
    refreshed = db.execute(list_outfits_query()).unique().scalars().all()
    return {"outfits": [serialize_outfit(outfit) for outfit in refreshed]}


@router.get("/insights/summary")
def insights_summary(_: str = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    return build_insights_summary(db)
