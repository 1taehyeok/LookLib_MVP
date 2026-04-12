from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, joinedload

from .assets import download_catalog_asset
from .catalog import derive_item_operating_name, derive_stock_count, load_catalog_rows, tag_pairs
from .config import get_settings
from .enums import (
    AvailabilityStatus,
    EventType,
    Gender,
    ImageDownloadStatus,
    IngestionStatus,
    ItemCategory,
    OutfitStatus,
    SessionChannel,
    TagKind,
)
from .manual_metadata import derive_manual_metadata, load_manual_metadata
from .models import (
    IngestionRun,
    InteractionEvent,
    Item,
    ItemTag,
    Outfit,
    OutfitItem,
    OutfitTag,
    PosPurchaseEvent,
    ShopperSession,
    Store,
    StoreItemStatus,
    Tag,
    make_id,
    utcnow,
)


@dataclass(slots=True)
class ItemQueryFilters:
    role: ItemCategory | str | None = None
    q: str | None = None
    genders: tuple[Gender | str, ...] = ()
    season_buckets: tuple[str, ...] = ()
    color_tones: tuple[str, ...] = ()
    fits: tuple[str, ...] = ()
    mood_slugs: tuple[str, ...] = ()
    tpo_slugs: tuple[str, ...] = ()
    availability_statuses: tuple[AvailabilityStatus | str, ...] = ()
    is_active: bool | None = None
    exclude_item_ids: tuple[str, ...] = ()
    min_stock_count: int | None = None
    limit: int | None = None


@dataclass(slots=True, frozen=True)
class ItemRecommendationInput:
    item_id: str
    source_item_id: str
    category: str
    operating_name: str
    gender: str
    fit: str
    color_tone: str
    season_bucket: str
    temperature_min_c: int
    temperature_max_c: int
    mood_slugs: tuple[str, ...]
    tpo_slugs: tuple[str, ...]
    availability_status: str | None
    stock_count: int
    is_active: bool


def ensure_default_store(session: Session) -> Store:
    settings = get_settings()
    store = session.execute(select(Store).where(Store.name == settings.default_store_name)).scalar_one_or_none()
    if store is None:
        store = Store(id=make_id(), name=settings.default_store_name)
        session.add(store)
        session.flush()
    return store


def get_or_create_tag(session: Session, *, kind: TagKind, slug: str, label: str) -> Tag:
    tag = session.execute(select(Tag).where(Tag.kind == kind, Tag.slug == slug)).scalar_one_or_none()
    if tag is None:
        tag = Tag(id=make_id(), kind=kind, slug=slug, label=label)
        session.add(tag)
        session.flush()
    return tag


def _coerce_enum(value, enum_cls: type):
    if isinstance(value, enum_cls):
        return value
    return enum_cls(str(value))


def _coerce_enums(values: tuple, enum_cls: type) -> tuple:
    return tuple(_coerce_enum(value, enum_cls) for value in values if value is not None)


def _normalize_strings(values: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(value.strip().lower() for value in values if value and value.strip())


def _extract_manual_operating_name(payload: dict[str, Any] | None) -> str | None:
    if not payload:
        return None
    raw = payload.get("operatingName") or payload.get("operating_name")
    if not isinstance(raw, str):
        return None
    normalized = raw.strip()
    return normalized or None


def _extract_manual_stock_count(payload: dict[str, Any] | None) -> int | None:
    if not payload:
        return None
    for key in ("stockCount", "stock_count"):
        raw = payload.get(key)
        if raw is None or raw == "" or isinstance(raw, bool):
            continue
        try:
            value = int(raw)
        except (TypeError, ValueError):
            continue
        if value >= 0:
            return value
    return None


def _build_manual_metadata(
    payload: dict[str, Any] | None,
    *,
    display_zone: str | None,
    display_rack: str | None,
    display_note: str | None,
    operating_name: str,
    stock_count: int,
) -> dict[str, Any]:
    metadata = dict(payload or {})
    metadata["displayZone"] = display_zone
    metadata["displayRack"] = display_rack
    metadata["displayNote"] = display_note
    metadata["display_zone"] = display_zone
    metadata["display_rack"] = display_rack
    metadata["display_note"] = display_note
    metadata["operatingName"] = operating_name
    metadata["operating_name"] = operating_name
    metadata["stockCount"] = stock_count
    metadata["stock_count"] = stock_count
    return metadata


def _generated_operating_name(item: Item) -> str:
    return derive_item_operating_name(
        sub_category=item.sub_category,
        gender=item.gender,
        fit=item.fit,
        color_tone=item.color_tone,
    )


def _apply_item_filters(stmt, filters: ItemQueryFilters | None):
    if filters is None:
        return stmt

    if filters.role is not None:
        stmt = stmt.where(Item.category == _coerce_enum(filters.role, ItemCategory))

    if filters.q and filters.q.strip():
        pattern = f"%{filters.q.strip()}%"
        stmt = stmt.where(
            or_(
                Item.source_item_id.ilike(pattern),
                Item.operating_name.ilike(pattern),
                Item.sub_category.ilike(pattern),
                Item.fit.ilike(pattern),
                Item.color_tone.ilike(pattern),
            )
        )

    genders = _coerce_enums(filters.genders, Gender)
    if genders:
        stmt = stmt.where(Item.gender.in_(genders))

    season_buckets = _normalize_strings(filters.season_buckets)
    if season_buckets:
        stmt = stmt.where(Item.season_bucket.in_(season_buckets))

    color_tones = _normalize_strings(filters.color_tones)
    if color_tones:
        stmt = stmt.where(Item.color_tone.in_(color_tones))

    fits = _normalize_strings(filters.fits)
    if fits:
        stmt = stmt.where(Item.fit.in_(fits))

    mood_slugs = _normalize_strings(filters.mood_slugs)
    if mood_slugs:
        stmt = stmt.where(Item.tags.any(ItemTag.tag.has(and_(Tag.kind == TagKind.MOOD, Tag.slug.in_(mood_slugs)))))

    tpo_slugs = _normalize_strings(filters.tpo_slugs)
    if tpo_slugs:
        stmt = stmt.where(Item.tags.any(ItemTag.tag.has(and_(Tag.kind == TagKind.TPO, Tag.slug.in_(tpo_slugs)))))

    availability_statuses = _coerce_enums(filters.availability_statuses, AvailabilityStatus)
    if availability_statuses:
        stmt = stmt.where(Item.status_entry.has(StoreItemStatus.availability_status.in_(availability_statuses)))

    if filters.is_active is not None:
        stmt = stmt.where(Item.is_active.is_(filters.is_active))

    if filters.exclude_item_ids:
        stmt = stmt.where(Item.id.notin_(filters.exclude_item_ids))

    if filters.min_stock_count is not None:
        stmt = stmt.where(Item.status_entry.has(StoreItemStatus.stock_count >= filters.min_stock_count))

    if filters.limit is not None:
        stmt = stmt.limit(filters.limit)

    return stmt


def list_items_query(*, filters: ItemQueryFilters | None = None):
    stmt = (
        select(Item)
        .options(joinedload(Item.tags).joinedload(ItemTag.tag), joinedload(Item.status_entry))
        .order_by(Item.source_item_id)
    )
    return _apply_item_filters(stmt, filters)


def list_items(session: Session, *, filters: ItemQueryFilters | None = None) -> list[Item]:
    return session.execute(list_items_query(filters=filters)).unique().scalars().all()


def load_admin_items(
    session: Session,
    *,
    role: str | None = None,
    category: str | None = None,
    q: str | None = None,
    gender: list[str] | None = None,
    mood: list[str] | None = None,
    tpo: list[str] | None = None,
    color_tone: list[str] | None = None,
    exclude_item_ids: list[str] | None = None,
    limit: int | None = None,
) -> list[Item]:
    resolved_role = role or category
    filters = ItemQueryFilters(
        role=resolved_role,
        q=q,
        genders=tuple(gender or ()),
        color_tones=tuple(color_tone or ()),
        mood_slugs=tuple(mood or ()),
        tpo_slugs=tuple(tpo or ()),
        exclude_item_ids=tuple(exclude_item_ids or ()),
        limit=limit,
    )
    return list_items(session, filters=filters)


def build_item_recommendation_inputs(
    session: Session, *, filters: ItemQueryFilters | None = None
) -> list[ItemRecommendationInput]:
    items = list_items(session, filters=filters)
    inputs: list[ItemRecommendationInput] = []
    for item in items:
        mood_slugs = tuple(sorted(link.tag.slug for link in item.tags if link.tag.kind == TagKind.MOOD))
        tpo_slugs = tuple(sorted(link.tag.slug for link in item.tags if link.tag.kind == TagKind.TPO))
        inputs.append(
            ItemRecommendationInput(
                item_id=item.id,
                source_item_id=item.source_item_id,
                category=item.category.value,
                operating_name=item.operating_name,
                gender=item.gender.value,
                fit=item.fit,
                color_tone=item.color_tone,
                season_bucket=item.season_bucket,
                temperature_min_c=item.temperature_min_c,
                temperature_max_c=item.temperature_max_c,
                mood_slugs=mood_slugs,
                tpo_slugs=tpo_slugs,
                availability_status=item.status_entry.availability_status.value if item.status_entry else None,
                stock_count=item.status_entry.stock_count if item.status_entry else 0,
                is_active=item.is_active,
            )
        )
    return inputs


def list_outfits_query(*, published_only: bool = False):
    stmt = (
        select(Outfit)
        .options(
            joinedload(Outfit.items).joinedload(OutfitItem.item).joinedload(Item.tags).joinedload(ItemTag.tag),
            joinedload(Outfit.items).joinedload(OutfitItem.item).joinedload(Item.status_entry),
            joinedload(Outfit.tags).joinedload(OutfitTag.tag),
        )
        .order_by(Outfit.priority_rank, Outfit.created_at)
    )
    if published_only:
        stmt = stmt.where(Outfit.status == OutfitStatus.PUBLISHED)
    return stmt


def build_insights_summary(session: Session) -> dict:
    published_outfits = session.scalar(select(func.count()).select_from(Outfit).where(Outfit.status == OutfitStatus.PUBLISHED)) or 0
    draft_outfits = session.scalar(select(func.count()).select_from(Outfit).where(Outfit.status == OutfitStatus.DRAFT)) or 0
    active_items = session.scalar(select(func.count()).select_from(Item).where(Item.is_active.is_(True))) or 0
    low_stock = session.scalar(
        select(func.count()).select_from(StoreItemStatus).where(StoreItemStatus.availability_status == AvailabilityStatus.LOW)
    ) or 0
    out_stock = session.scalar(
        select(func.count()).select_from(StoreItemStatus).where(StoreItemStatus.availability_status == AvailabilityStatus.OUT)
    ) or 0

    event_counts: dict[str, int] = {}
    for event_type in EventType:
        event_counts[event_type.value] = session.scalar(
            select(func.count()).select_from(InteractionEvent).where(InteractionEvent.event_type == event_type)
        ) or 0

    purchases = session.execute(select(PosPurchaseEvent)).scalars().all()
    lookups = session.execute(
        select(InteractionEvent).where(InteractionEvent.event_type == EventType.LOCATION_LOOKUP)
    ).scalars().all()
    attribution = 0
    for purchase in purchases:
        if not purchase.item_id:
            continue
        match = next(
            (
                lookup
                for lookup in lookups
                if lookup.store_id == purchase.store_id
                and lookup.item_id == purchase.item_id
                and lookup.occurred_at <= purchase.purchased_at <= lookup.occurred_at + timedelta(minutes=30)
            ),
            None,
        )
        if match:
            attribution += 1

    return {
        "publishedOutfitCount": int(published_outfits),
        "draftOutfitCount": int(draft_outfits),
        "lowStockCount": int(low_stock),
        "attributionCandidateCount": int(attribution),
        "locationLookupCount": int(event_counts.get(EventType.LOCATION_LOOKUP.value, 0)),
        "interestCount": int(event_counts.get(EventType.INTEREST.value, 0)),
        "ratingCount": int(event_counts.get(EventType.RATING.value, 0)),
        "activeItemCount": int(active_items),
        "outOfStockCount": int(out_stock),
        "eventCounts": event_counts,
    }


def import_catalog(session: Session, *, download_images: bool = False, csv_path: Path | None = None) -> IngestionRun:
    settings = get_settings()
    source = csv_path or (settings.input_dir / "cralwling.csv")
    manual_path = settings.project_root / "tests" / "fixtures" / "manual_item_metadata.json"
    manual = load_manual_metadata(manual_path)
    store = ensure_default_store(session)
    rows = load_catalog_rows(source)

    run = IngestionRun(id=make_id(), source_name=source.name, status=IngestionStatus.RUNNING)
    session.add(run)
    session.flush()

    inserted = 0
    updated = 0
    downloaded = 0

    for index, row in enumerate(rows):
        item = session.execute(
            select(Item).where(Item.store_id == store.id, Item.source_item_id == row.source_item_id)
        ).scalar_one_or_none()
        manual_payload = {
            **derive_manual_metadata(index, row.source_item_id),
            **manual.get(row.source_item_id, {}),
            **(item.manual_metadata if item is not None else {}),
        }
        resolved_operating_name = _extract_manual_operating_name(manual_payload) or row.operating_name
        resolved_stock_count = _extract_manual_stock_count(manual_payload)
        if resolved_stock_count is None:
            resolved_stock_count = row.stock_count
        display_zone = manual_payload.get("displayZone")
        display_rack = manual_payload.get("displayRack")
        display_note = manual_payload.get("displayNote")
        metadata_json = _build_manual_metadata(
            manual_payload,
            display_zone=display_zone,
            display_rack=display_rack,
            display_note=display_note,
            operating_name=resolved_operating_name,
            stock_count=resolved_stock_count,
        )
        if item is None:
            item = Item(
                id=make_id(),
                store_id=store.id,
                source_item_id=row.source_item_id,
                operating_name=resolved_operating_name,
                category=row.category,
                sub_category=row.sub_category,
                gender=row.gender,
                fit=row.fit,
                color_tone=row.color_tone,
                source_image_url=row.source_image_url,
                temperature_min_c=row.temperature_min_c,
                temperature_max_c=row.temperature_max_c,
                season_bucket=row.season_bucket,
                display_zone=display_zone,
                display_rack=display_rack,
                display_note=display_note,
                manual_metadata=metadata_json,
                source_row_hash=row.source_row_hash,
            )
            session.add(item)
            session.flush()
            inserted += 1
        else:
            item.operating_name = resolved_operating_name
            item.category = row.category
            item.sub_category = row.sub_category
            item.gender = row.gender
            item.fit = row.fit
            item.color_tone = row.color_tone
            item.source_image_url = row.source_image_url
            item.temperature_min_c = row.temperature_min_c
            item.temperature_max_c = row.temperature_max_c
            item.season_bucket = row.season_bucket
            item.display_zone = display_zone
            item.display_rack = display_rack
            item.display_note = display_note
            item.manual_metadata = metadata_json
            item.source_row_hash = row.source_row_hash
            item.updated_at = utcnow()
            updated += 1

        status_entry = session.execute(select(StoreItemStatus).where(StoreItemStatus.item_id == item.id)).scalar_one_or_none()
        if status_entry is None:
            status_entry = StoreItemStatus(
                id=make_id(),
                item_id=item.id,
                availability_status=AvailabilityStatus.AVAILABLE,
                stock_count=resolved_stock_count,
                note="seeded",
            )
            session.add(status_entry)
        else:
            status_entry.stock_count = resolved_stock_count

        item.tags.clear()
        session.flush()
        for kind, slug, label in tag_pairs(row):
            tag = get_or_create_tag(session, kind=kind, slug=slug, label=label)
            item.tags.append(ItemTag(id=make_id(), tag=tag))

        if download_images:
            item.local_image_path, ok, downloaded_at = download_catalog_asset(item.source_item_id, item.source_image_url)
            item.image_download_status = ImageDownloadStatus.DOWNLOADED if ok else ImageDownloadStatus.FAILED
            item.downloaded_at = downloaded_at
            downloaded += 1

    run.inserted_count = inserted
    run.updated_count = updated
    run.downloaded_asset_count = downloaded
    run.finished_at = utcnow()
    run.status = IngestionStatus.SUCCEEDED
    session.commit()
    return run


def redownload_catalog_images(session: Session) -> int:
    count = 0
    items = session.execute(select(Item).order_by(Item.source_item_id)).scalars().all()
    for item in items:
        item.local_image_path, ok, downloaded_at = download_catalog_asset(item.source_item_id, item.source_image_url)
        item.image_download_status = ImageDownloadStatus.DOWNLOADED if ok else ImageDownloadStatus.FAILED
        item.downloaded_at = downloaded_at
        count += 1
    session.commit()
    return count


def seed_demo_data(session: Session) -> dict:
    store = ensure_default_store(session)
    items = session.execute(select(Item).order_by(Item.source_item_id)).scalars().all()
    if not items:
        raise RuntimeError("Import catalog before seeding demo data.")

    for item in items:
        resolved_operating_name = _extract_manual_operating_name(item.manual_metadata) or item.operating_name or _generated_operating_name(item)
        resolved_stock_count = _extract_manual_stock_count(item.manual_metadata)
        if resolved_stock_count is None:
            resolved_stock_count = item.status_entry.stock_count if item.status_entry else derive_stock_count(item.source_item_id)
        item.operating_name = resolved_operating_name
        item.manual_metadata = _build_manual_metadata(
            item.manual_metadata,
            display_zone=item.display_zone,
            display_rack=item.display_rack,
            display_note=item.display_note,
            operating_name=resolved_operating_name,
            stock_count=resolved_stock_count,
        )
        if item.status_entry is None:
            session.add(
                StoreItemStatus(
                    id=make_id(),
                    item_id=item.id,
                    availability_status=AvailabilityStatus.AVAILABLE,
                    stock_count=resolved_stock_count,
                    note="seeded",
                )
            )
        else:
            item.status_entry.stock_count = resolved_stock_count

    session.query(InteractionEvent).delete()
    session.query(PosPurchaseEvent).delete()
    session.query(OutfitTag).delete()
    session.query(OutfitItem).delete()
    session.query(Outfit).delete()
    session.flush()

    tops = [item for item in items if item.category == ItemCategory.TOP]
    bottoms = [item for item in items if item.category == ItemCategory.BOTTOM]
    outers = [item for item in items if item.category == ItemCategory.OUTER]
    created: list[Outfit] = []
    templates = [
        ("Daily Minimal", "casual", "daily", OutfitStatus.PUBLISHED),
        ("Office Smart", "minimal", "office", OutfitStatus.PUBLISHED),
        ("Travel Layer", "street", "travel", OutfitStatus.PUBLISHED),
        ("Date Modern", "feminine", "date", OutfitStatus.PUBLISHED),
        ("Outdoor Cozy", "casual", "outdoor", OutfitStatus.DRAFT),
    ]
    for index, (title, mood, tpo, status) in enumerate(templates):
        top = tops[index % len(tops)]
        bottom = bottoms[index % len(bottoms)]
        outer = outers[index % len(outers)]
        outfit = Outfit(
            id=make_id(),
            store_id=store.id,
            title=title,
            hero_image_path=top.local_image_path,
            summary_tags=[mood, tpo],
            status=status,
            priority_rank=index + 1,
            metadata_json={"occasion": tpo, "mood": mood},
            created_by="seed",
            published_at=utcnow() if status == OutfitStatus.PUBLISHED else None,
        )
        session.add(outfit)
        session.flush()
        session.add_all(
            [
                OutfitItem(id=make_id(), outfit_id=outfit.id, item_id=top.id, role=ItemCategory.TOP, sort_order=1),
                OutfitItem(id=make_id(), outfit_id=outfit.id, item_id=bottom.id, role=ItemCategory.BOTTOM, sort_order=2),
            ]
        )
        if index % 2 == 0:
            session.add(OutfitItem(id=make_id(), outfit_id=outfit.id, item_id=outer.id, role=ItemCategory.OUTER, sort_order=3))
        linked_ids: set[str] = set()
        for tag_link in top.tags[:2] + bottom.tags[:2]:
            if tag_link.tag_id not in linked_ids:
                session.add(OutfitTag(id=make_id(), outfit_id=outfit.id, tag_id=tag_link.tag_id))
                linked_ids.add(tag_link.tag_id)
        created.append(outfit)

    base_time = datetime.now(timezone.utc) - timedelta(hours=1)
    sessions = []
    for channel in (SessionChannel.TABLET, SessionChannel.QR_WEB):
        session_obj = ShopperSession(id=make_id(), store_id=store.id, channel=channel, started_at=base_time)
        session.add(session_obj)
        session.flush()
        sessions.append(session_obj)

    for index, outfit in enumerate(created[:4]):
        primary_item = session.execute(
            select(OutfitItem).where(OutfitItem.outfit_id == outfit.id, OutfitItem.role == ItemCategory.TOP)
        ).scalar_one()
        event_times = [
            base_time + timedelta(minutes=index * 10),
            base_time + timedelta(minutes=index * 10 + 1),
            base_time + timedelta(minutes=index * 10 + 2),
            base_time + timedelta(minutes=index * 10 + 3),
        ]
        session.add_all(
            [
                InteractionEvent(
                    id=make_id(),
                    session_id=sessions[0].id,
                    store_id=store.id,
                    outfit_id=outfit.id,
                    item_id=primary_item.item_id,
                    event_type=EventType.FEED_VIEW,
                    event_value={"source": "tablet"},
                    occurred_at=event_times[0],
                ),
                InteractionEvent(
                    id=make_id(),
                    session_id=sessions[0].id,
                    store_id=store.id,
                    outfit_id=outfit.id,
                    item_id=primary_item.item_id,
                    event_type=EventType.OUTFIT_OPEN,
                    event_value={"source": "feed"},
                    occurred_at=event_times[1],
                ),
                InteractionEvent(
                    id=make_id(),
                    session_id=sessions[0].id,
                    store_id=store.id,
                    outfit_id=outfit.id,
                    item_id=primary_item.item_id,
                    event_type=EventType.LOCATION_LOOKUP,
                    event_value={"displayZone": "Front Zone"},
                    occurred_at=event_times[2],
                ),
                InteractionEvent(
                    id=make_id(),
                    session_id=sessions[0].id,
                    store_id=store.id,
                    outfit_id=outfit.id,
                    item_id=primary_item.item_id,
                    event_type=EventType.INTEREST,
                    event_value={"value": True},
                    occurred_at=event_times[3],
                ),
            ]
        )
    session.commit()
    return {"seededOutfits": len(created), "seededSessions": len(sessions)}


def import_pos_fixture(session: Session, fixture_path: Path | None = None) -> int:
    import csv
    import json

    settings = get_settings()
    path = fixture_path or settings.project_root / "tests" / "fixtures" / "pos" / "pos_purchases.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        sample_items = session.execute(select(Item).order_by(Item.source_item_id).limit(6)).scalars().all()
        rows = []
        now = utcnow()
        for index, item in enumerate(sample_items):
            rows.append(
                {
                    "source_receipt_id": f"POS-{index + 1:03d}",
                    "source_item_id": item.source_item_id,
                    "purchased_at": (now + timedelta(minutes=10 + index * 5)).isoformat(),
                }
            )
        if path.suffix.lower() == ".json":
            path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["source_receipt_id", "source_item_id", "purchased_at"])
                writer.writeheader()
                writer.writerows(rows)

    session.query(PosPurchaseEvent).delete()
    count = 0
    store = ensure_default_store(session)
    if path.suffix.lower() == ".json":
        rows = json.loads(path.read_text(encoding="utf-8"))
    else:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
    for row in rows:
        item = session.execute(select(Item).where(Item.source_item_id == row["source_item_id"])).scalar_one_or_none()
        session.add(
            PosPurchaseEvent(
                id=make_id(),
                store_id=store.id,
                source_receipt_id=row["source_receipt_id"],
                item_id=item.id if item else None,
                source_item_id=row["source_item_id"],
                purchased_at=datetime.fromisoformat(row["purchased_at"]),
                imported_at=utcnow(),
                source_payload={"fixture": True},
            )
        )
        count += 1
    session.commit()
    return count


def reset_db(session: Session) -> None:
    for model in (
        PosPurchaseEvent,
        InteractionEvent,
        ShopperSession,
        OutfitTag,
        OutfitItem,
        Outfit,
        StoreItemStatus,
        ItemTag,
        Tag,
        Item,
        Store,
    ):
        session.query(model).delete()
    session.commit()
