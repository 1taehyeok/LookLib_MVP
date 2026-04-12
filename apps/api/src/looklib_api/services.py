from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from looklib_db.enums import AvailabilityStatus, EventType, ItemCategory, OutfitStatus, SessionChannel, TagKind
from looklib_db.models import InteractionEvent, Item, Outfit, OutfitItem, OutfitTag, ShopperSession, StoreItemStatus
from looklib_db.repository import ensure_default_store, get_or_create_tag, list_items_query

from .errors import AppError
from .workbench import create_compose_preview, persist_ai_workbench_assets, selected_result_image_path

UNSET = object()


def extract_item_operating_name(item: Item) -> str | None:
    direct_value = getattr(item, "operating_name", None)
    if isinstance(direct_value, str):
        normalized = direct_value.strip()
        if normalized:
            return normalized
    metadata = item.manual_metadata or {}
    value = metadata.get("operatingName") or metadata.get("operating_name")
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    return normalized or None


def extract_item_stock_count(item: Item) -> int | None:
    status_entry = getattr(item, "status_entry", None)
    direct_value = getattr(status_entry, "stock_count", None) if status_entry is not None else None
    if isinstance(direct_value, int) and not isinstance(direct_value, bool) and direct_value >= 0:
        return direct_value
    metadata = item.manual_metadata or {}
    for key in ("stockCount", "stock_count"):
        raw = metadata.get(key)
        if raw is None or raw == "" or isinstance(raw, bool):
            continue
        try:
            value = int(raw)
        except (TypeError, ValueError):
            continue
        return value if value >= 0 else None
    return None


def update_item_manual_metadata(
    item: Item,
    *,
    manual_metadata: dict[str, Any] | None = None,
    operating_name: str | None | object = UNSET,
    stock_count: int | None | object = UNSET,
) -> None:
    metadata = dict(manual_metadata if manual_metadata is not None else (item.manual_metadata or {}))
    if operating_name is not UNSET:
        normalized_name = operating_name.strip() if isinstance(operating_name, str) else None
        if normalized_name and hasattr(item, "operating_name"):
            item.operating_name = normalized_name
        if normalized_name:
            metadata["operatingName"] = normalized_name
            metadata["operating_name"] = normalized_name
        else:
            metadata.pop("operatingName", None)
            metadata.pop("operating_name", None)
    if stock_count is not UNSET:
        if hasattr(StoreItemStatus, "stock_count"):
            status = item.status_entry or (StoreItemStatus(item_id=item.id) if stock_count is not None else None)
            if status is not None and stock_count is not None:
                status.stock_count = stock_count
                item.status_entry = status
        if stock_count is None:
            metadata.pop("stockCount", None)
            metadata.pop("stock_count", None)
        else:
            metadata["stockCount"] = stock_count
            metadata["stock_count"] = stock_count
    item.manual_metadata = metadata


def normalize_summary_tags(summary_tags: Sequence[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for tag in summary_tags:
        if not isinstance(tag, str):
            continue
        value = tag.strip()
        if not value or value.lower() in seen:
            continue
        normalized.append(value)
        seen.add(value.lower())
    return normalized


def validate_publishable_outfit(
    *,
    title: str,
    hero_image_path: str | None,
    summary_tags: Sequence[str],
    top_item_id: str | None,
    bottom_item_id: str | None,
    metadata: Mapping[str, Any] | None = None,
) -> None:
    missing_fields: list[str] = []
    if not title.strip():
        missing_fields.append("title")
    if not hero_image_path or not hero_image_path.strip():
        missing_fields.append("heroImagePath")
    if not normalize_summary_tags(summary_tags):
        missing_fields.append("summaryTags")
    if not top_item_id:
        missing_fields.append("topItemId")
    if not bottom_item_id:
        missing_fields.append("bottomItemId")
    if metadata and metadata.get("workbenchMode") == "ai" and not selected_result_image_path(metadata):
        missing_fields.append("selectedResultImagePath")
    if missing_fields:
        raise AppError(
            status_code=422,
            code="outfit_not_publishable",
            message="Outfit must include title, hero image, summary tags, top, bottom, and a selected result before publishing",
            details={"missingFields": missing_fields},
        )


def outfit_role_item_ids(outfit: Outfit) -> dict[str, str]:
    return {link.role.value: link.item_id for link in outfit.items}


def _normalize_filters(values: Sequence[str] | None) -> set[str]:
    normalized: set[str] = set()
    for value in values or []:
        if value is None:
            continue
        for part in str(value).split(","):
            candidate = part.strip().lower()
            if candidate:
                normalized.add(candidate)
    return normalized


def _item_tag_set(item: Item, kind: str) -> set[str]:
    values: set[str] = set()
    for link in item.tags:
        if link.tag.kind.value != kind:
            continue
        values.add(link.tag.slug.lower())
        values.add(link.tag.label.lower())
    return values


def _temperature_overlap(a: Item, b: Item) -> bool:
    return max(a.temperature_min_c, b.temperature_min_c) <= min(a.temperature_max_c, b.temperature_max_c)


def _gender_compatible(a: Item, b: Item) -> bool:
    return a.gender == b.gender or a.gender.value == "unisex" or b.gender.value == "unisex"


def _is_neutral_tone(value: str) -> bool:
    lowered = value.lower()
    return any(token in lowered for token in ("black", "white", "gray", "grey", "beige", "cream", "navy"))


def infer_target_role(*, top_item_id: str | None, bottom_item_id: str | None, target_role: str | None) -> str:
    if target_role:
        return target_role
    if top_item_id and not bottom_item_id:
        return ItemCategory.BOTTOM.value
    return ItemCategory.OUTER.value


def build_recommendation_candidates(
    session: Session,
    *,
    top_item_id: str | None,
    bottom_item_id: str | None,
    outer_item_id: str | None,
    target_role: str | None,
    q: str | None = None,
    gender: Sequence[str] | None = None,
    mood: Sequence[str] | None = None,
    tpo: Sequence[str] | None = None,
    color_tone: Sequence[str] | None = None,
    exclude_item_ids: Sequence[str] | None = None,
    limit: int = 8,
) -> dict[str, Any]:
    items = session.execute(list_items_query()).unique().scalars().all()
    by_id = {item.id: item for item in items}
    selected_items = [by_id[item_id] for item_id in [top_item_id, bottom_item_id, outer_item_id] if item_id and item_id in by_id]
    resolved_target_role = infer_target_role(
        top_item_id=top_item_id,
        bottom_item_id=bottom_item_id,
        target_role=target_role,
    )
    query = q.strip().lower() if q and q.strip() else None
    gender_filters = _normalize_filters(gender)
    mood_filters = _normalize_filters(mood)
    tpo_filters = _normalize_filters(tpo)
    color_filters = _normalize_filters(color_tone)
    excluded_ids = _normalize_filters(exclude_item_ids) | {item.id.lower() for item in selected_items}

    selected_mood_tags = set().union(*[_item_tag_set(item, "mood") for item in selected_items]) if selected_items else set()
    selected_tpo_tags = set().union(*[_item_tag_set(item, "tpo") for item in selected_items]) if selected_items else set()
    selected_color_tones = {item.color_tone.lower() for item in selected_items}

    ranked: list[dict[str, Any]] = []
    for item in items:
        availability_status = item.status_entry.availability_status.value if item.status_entry else AvailabilityStatus.AVAILABLE.value
        stock_count = extract_item_stock_count(item) or 0
        if item.category.value != resolved_target_role:
            continue
        if item.id.lower() in excluded_ids:
            continue
        if not item.is_active:
            continue
        if availability_status == AvailabilityStatus.OUT.value or stock_count <= 0:
            continue
        if gender_filters and item.gender.value.lower() not in gender_filters:
            continue
        if query:
            searchable = [
                extract_item_operating_name(item) or "",
                item.source_item_id,
                item.sub_category,
                item.color_tone,
            ]
            if not any(query in value.lower() for value in searchable if isinstance(value, str)):
                continue
        if any(not _gender_compatible(item, selected) for selected in selected_items):
            continue
        if any(not _temperature_overlap(item, selected) for selected in selected_items):
            continue
        candidate_mood_tags = _item_tag_set(item, "mood")
        candidate_tpo_tags = _item_tag_set(item, "tpo")
        if mood_filters and not (candidate_mood_tags & mood_filters):
            continue
        if tpo_filters and not (candidate_tpo_tags & tpo_filters):
            continue
        if color_filters and item.color_tone.lower() not in color_filters:
            continue

        reasons: list[str] = []
        score = 0.0

        shared_mood = sorted((candidate_mood_tags & selected_mood_tags) | (candidate_mood_tags & mood_filters))
        shared_tpo = sorted((candidate_tpo_tags & selected_tpo_tags) | (candidate_tpo_tags & tpo_filters))
        if shared_mood:
            score += 3.0 + len(shared_mood)
            reasons.append(f"mood overlap: {', '.join(shared_mood[:2])}")
        if shared_tpo:
            score += 3.0 + len(shared_tpo)
            reasons.append(f"TPO overlap: {', '.join(shared_tpo[:2])}")
        if any(selected.color_tone.lower() == item.color_tone.lower() for selected in selected_items):
            score += 2.0
            reasons.append("color tone match")
        elif _is_neutral_tone(item.color_tone) or any(_is_neutral_tone(value) for value in selected_color_tones):
            score += 1.0
            reasons.append("neutral color pairing")
        if stock_count == 1 or availability_status == AvailabilityStatus.LOW.value:
            score += 0.5
            reasons.append("last-piece stock")
        else:
            score += 1.0
            reasons.append("stable stock")
        score += 1.0
        reasons.append("temperature compatible")
        ranked.append(
            {
                "item": item,
                "score": round(score, 2),
                "matchReasons": reasons,
            }
        )

    ranked.sort(key=lambda candidate: (-candidate["score"], extract_item_operating_name(candidate["item"]) or candidate["item"].source_item_id))
    summary_tags_suggestion: list[str] = []
    for selected in selected_items:
        for link in selected.tags:
            label = link.tag.label
            if label not in summary_tags_suggestion:
                summary_tags_suggestion.append(label)

    return {
        "targetRole": resolved_target_role,
        "appliedRules": [
            "category combination",
            "gender compatibility",
            "mood/tpo overlap",
            "temperature overlap",
            "color tone harmony",
            "exclude inactive and out-of-stock items",
        ],
        "summaryTagsSuggestion": summary_tags_suggestion[:4],
        "candidates": ranked[:limit],
    }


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

    normalized_title = title.strip()
    normalized_summary_tags = normalize_summary_tags(summary_tags)
    normalized_metadata = dict(metadata or {})
    resolved_hero_image_path = (hero_image_path or top.local_image_path or top.source_image_url or "").strip() or None
    store = ensure_default_store(session)
    outfit = existing_outfit or Outfit(
        store_id=store.id,
        title=normalized_title,
        hero_image_path=resolved_hero_image_path,
        summary_tags=normalized_summary_tags,
        status=OutfitStatus.DRAFT,
        priority_rank=priority_rank,
        metadata_json=normalized_metadata,
        created_by="admin",
    )
    session.add(outfit)
    session.flush()

    if normalized_metadata.get("workbenchMode") == "ai":
        if not normalized_metadata.get("compositeImagePath"):
            preview = create_compose_preview(
                top=top,
                bottom=bottom,
                outer=outer,
                model_settings=normalized_metadata.get("modelSettings"),
            )
            normalized_metadata["compositeImagePath"] = preview["compositeImagePath"]
            normalized_metadata["modelSettings"] = normalized_metadata.get("modelSettings") or {}
            normalized_metadata["modelSettingsSummary"] = normalized_metadata.get("modelSettingsSummary") or ""
        resolved_hero_image_path, normalized_metadata = persist_ai_workbench_assets(
            outfit_id=outfit.id,
            composite_image_path=resolved_hero_image_path or normalized_metadata.get("compositeImagePath"),
            metadata=normalized_metadata,
        )

    if status == OutfitStatus.PUBLISHED.value:
        validate_publishable_outfit(
            title=normalized_title,
            hero_image_path=resolved_hero_image_path,
            summary_tags=normalized_summary_tags,
            top_item_id=top.id,
            bottom_item_id=bottom.id,
            metadata=normalized_metadata,
        )

    outfit.title = normalized_title
    outfit.hero_image_path = resolved_hero_image_path
    outfit.summary_tags = normalized_summary_tags
    outfit.status = OutfitStatus(status)
    outfit.priority_rank = priority_rank
    outfit.metadata_json = normalized_metadata
    outfit.published_at = datetime.now(timezone.utc) if outfit.status == OutfitStatus.PUBLISHED else None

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
    for tag_label in normalized_summary_tags:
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
