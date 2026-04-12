from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from looklib_db.config import get_settings
from looklib_db.enums import AvailabilityStatus, OutfitStatus
from looklib_db.models import Outfit, StoreItemStatus
from looklib_db.repository import build_insights_summary, import_catalog, list_outfits_query, load_admin_items

from ..deps import get_db, require_admin
from ..errors import AppError
from ..schemas import (
    ComposePreviewRequest,
    GenerateResultsRequest,
    ItemLocationPatchRequest,
    ItemPatchRequest,
    ItemStatusPatchRequest,
    LoginRequest,
    OutfitUpsertRequest,
    RecommendationCandidatesRequest,
    ReorderRequest,
)
from ..serializers import serialize_item, serialize_outfit
from ..services import (
    UNSET,
    build_recommendation_candidates,
    extract_item_stock_count,
    get_item_or_404,
    get_outfit_or_404,
    outfit_role_item_ids,
    update_item_manual_metadata,
    upsert_outfit,
    validate_publishable_outfit,
)
from ..workbench import create_compose_preview, create_generated_results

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
def admin_items(
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    role: str | None = Query(default=None),
    gender: list[str] = Query(default=[]),
    mood: list[str] = Query(default=[]),
    tpo: list[str] = Query(default=[]),
    color_tone: list[str] = Query(default=[], alias="colorTone"),
    exclude_item_ids: list[str] = Query(default=[], alias="excludeItemIds"),
    limit: int | None = Query(default=None, ge=1, le=60),
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    items = load_admin_items(
        db,
        role=role,
        category=category,
        q=q,
        gender=gender,
        mood=mood,
        tpo=tpo,
        color_tone=color_tone,
        exclude_item_ids=exclude_item_ids,
        limit=limit,
    )
    return {"items": [serialize_item(item) for item in items]}


@router.patch("/items/{item_id}")
def patch_item(
    item_id: str,
    payload: ItemPatchRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    item = get_item_or_404(db, item_id)
    if payload.operating_name is not None and not payload.operating_name.strip():
        raise AppError(status_code=422, code="invalid_operating_name", message="Operating name cannot be blank")
    if payload.display_zone is not None:
        item.display_zone = payload.display_zone
    if payload.display_rack is not None:
        item.display_rack = payload.display_rack
    if payload.display_note is not None:
        item.display_note = payload.display_note
    if payload.manual_metadata is not None or "operating_name" in payload.model_fields_set or "stock_count" in payload.model_fields_set:
        update_item_manual_metadata(
            item,
            manual_metadata=payload.manual_metadata if payload.manual_metadata is not None else None,
            operating_name=payload.operating_name if "operating_name" in payload.model_fields_set else UNSET,
            stock_count=payload.stock_count if "stock_count" in payload.model_fields_set else UNSET,
        )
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
    if payload.availability_status is None and payload.stock_count is None:
        raise AppError(status_code=422, code="missing_status_update", message="Provide availabilityStatus or stockCount")
    if payload.stock_count is not None:
        status.stock_count = payload.stock_count
    else:
        existing_count = extract_item_stock_count(item)
        if payload.availability_status == AvailabilityStatus.OUT.value:
            status.stock_count = 0
        elif payload.availability_status == AvailabilityStatus.LOW.value:
            status.stock_count = 1
        else:
            status.stock_count = max(existing_count or 0, 2)
    if payload.availability_status is not None:
        status.availability_status = AvailabilityStatus(payload.availability_status)
    else:
        status.availability_status = (
            AvailabilityStatus.OUT
            if status.stock_count <= 0
            else AvailabilityStatus.LOW
            if status.stock_count <= 1
            else AvailabilityStatus.AVAILABLE
        )
    status.note = payload.note if payload.note is not None else status.note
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


@router.post("/outfits/compose-preview")
def compose_preview(
    payload: ComposePreviewRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    top = get_item_or_404(db, payload.top_item_id)
    bottom = get_item_or_404(db, payload.bottom_item_id)
    outer = get_item_or_404(db, payload.outer_item_id) if payload.outer_item_id else None
    return create_compose_preview(
        top=top,
        bottom=bottom,
        outer=outer,
        model_settings=payload.model_settings,
    )


@router.post("/outfits/generate-results")
def generate_results(
    payload: GenerateResultsRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    top = get_item_or_404(db, payload.top_item_id)
    bottom = get_item_or_404(db, payload.bottom_item_id)
    outer = get_item_or_404(db, payload.outer_item_id) if payload.outer_item_id else None
    return create_generated_results(
        top=top,
        bottom=bottom,
        outer=outer,
        model_settings=payload.model_settings,
        prompt_text=payload.prompt_text,
        summary_tags=payload.summary_tags,
        variant_count=payload.variant_count,
    )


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
    role_item_ids = outfit_role_item_ids(outfit)
    top_item = next((link.item for link in outfit.items if link.role.value == "top"), None)
    resolved_hero_image_path = outfit.hero_image_path or (
        top_item.local_image_path or top_item.source_image_url if top_item is not None else None
    )
    validate_publishable_outfit(
        title=outfit.title,
        hero_image_path=resolved_hero_image_path,
        summary_tags=outfit.summary_tags,
        top_item_id=role_item_ids.get("top"),
        bottom_item_id=role_item_ids.get("bottom"),
        metadata=outfit.metadata_json,
    )
    updated = upsert_outfit(
        db,
        existing_outfit=outfit,
        title=outfit.title,
        top_item_id=role_item_ids["top"],
        bottom_item_id=role_item_ids["bottom"],
        outer_item_id=role_item_ids.get("outer"),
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


@router.post("/outfits/recommendation-candidates")
def recommendation_candidates(
    payload: RecommendationCandidatesRequest,
    _: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    candidates = build_recommendation_candidates(
        db,
        top_item_id=payload.top_item_id,
        bottom_item_id=payload.bottom_item_id,
        outer_item_id=payload.outer_item_id,
        target_role=payload.target_role,
        q=payload.q,
        gender=payload.gender,
        mood=payload.mood,
        tpo=payload.tpo,
        color_tone=payload.color_tone,
        exclude_item_ids=payload.exclude_item_ids,
        limit=payload.limit,
    )
    return {
        "targetRole": candidates["targetRole"],
        "appliedRules": candidates["appliedRules"],
        "summaryTagsSuggestion": candidates["summaryTagsSuggestion"],
        "candidates": [
            {
                "item": serialize_item(candidate["item"]),
                "score": candidate["score"],
                "matchReasons": candidate["matchReasons"],
            }
            for candidate in candidates["candidates"]
        ]
    }


@router.get("/insights/summary")
def insights_summary(_: str = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    return build_insights_summary(db)
