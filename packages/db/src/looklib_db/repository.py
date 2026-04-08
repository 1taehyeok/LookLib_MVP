from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from .assets import download_catalog_asset
from .catalog import load_catalog_rows, tag_pairs
from .config import get_settings
from .enums import (
    AvailabilityStatus,
    EventType,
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


def list_items_query():
    return (
        select(Item)
        .options(joinedload(Item.tags).joinedload(ItemTag.tag), joinedload(Item.status_entry))
        .order_by(Item.source_item_id)
    )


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
        manual_payload = {**derive_manual_metadata(index, row.source_item_id), **manual.get(row.source_item_id, {})}
        display_zone = manual_payload.get("displayZone")
        display_rack = manual_payload.get("displayRack")
        display_note = manual_payload.get("displayNote")
        metadata_json = {
            **manual_payload,
            "display_zone": display_zone,
            "display_rack": display_rack,
            "display_note": display_note,
        }
        if item is None:
            item = Item(
                id=make_id(),
                store_id=store.id,
                source_item_id=row.source_item_id,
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
            session.add(StoreItemStatus(id=make_id(), item_id=item.id, availability_status=AvailabilityStatus.AVAILABLE, note="seeded"))
            inserted += 1
        else:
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
                InteractionEvent(id=make_id(), session_id=sessions[0].id, store_id=store.id, outfit_id=outfit.id, item_id=primary_item.item_id, event_type=EventType.FEED_VIEW, event_value={"source": "tablet"}, occurred_at=event_times[0]),
                InteractionEvent(id=make_id(), session_id=sessions[0].id, store_id=store.id, outfit_id=outfit.id, item_id=primary_item.item_id, event_type=EventType.OUTFIT_OPEN, event_value={"source": "feed"}, occurred_at=event_times[1]),
                InteractionEvent(id=make_id(), session_id=sessions[0].id, store_id=store.id, outfit_id=outfit.id, item_id=primary_item.item_id, event_type=EventType.LOCATION_LOOKUP, event_value={"displayZone": "Front Zone"}, occurred_at=event_times[2]),
                InteractionEvent(id=make_id(), session_id=sessions[0].id, store_id=store.id, outfit_id=outfit.id, item_id=primary_item.item_id, event_type=EventType.INTEREST, event_value={"value": True}, occurred_at=event_times[3]),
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
    for model in (PosPurchaseEvent, InteractionEvent, ShopperSession, OutfitTag, OutfitItem, Outfit, StoreItemStatus, ItemTag, Tag, Item, Store):
        session.query(model).delete()
    session.commit()
