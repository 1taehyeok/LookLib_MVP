from __future__ import annotations

from looklib_db.models import Item, Outfit

from .services import extract_item_operating_name, extract_item_stock_count
from .workbench import enrich_generated_results_for_output, selected_result_image_path


def asset_url(path: str | None) -> str | None:
    if not path:
        return None
    normalized = path.replace("\\", "/")
    if normalized.startswith("storage/"):
        return f"/assets/{normalized.removeprefix('storage/')}"
    return normalized


def serialize_item(item: Item) -> dict:
    tags_by_kind: dict[str, list[dict]] = {"mood": [], "tpo": []}
    for link in item.tags:
        tags_by_kind[link.tag.kind.value].append({"id": link.tag.id, "slug": link.tag.slug, "label": link.tag.label})
    resolved_image_url = asset_url(item.local_image_path) or item.source_image_url
    return {
        "id": item.id,
        "storeId": item.store_id,
        "sourceItemId": item.source_item_id,
        "category": item.category.value,
        "subCategory": item.sub_category,
        "gender": item.gender.value,
        "fit": item.fit,
        "colorTone": item.color_tone,
        "sourceImageUrl": item.source_image_url,
        "imageUrl": resolved_image_url,
        "localImagePath": item.local_image_path,
        "localImageUrl": resolved_image_url if item.local_image_path else None,
        "imageDownloadStatus": item.image_download_status.value,
        "temperatureRange": [item.temperature_min_c, item.temperature_max_c],
        "seasonBucket": item.season_bucket,
        "displayZone": item.display_zone,
        "displayRack": item.display_rack,
        "displayNote": item.display_note,
        "operatingName": extract_item_operating_name(item),
        "stockCount": extract_item_stock_count(item),
        "manualMetadata": item.manual_metadata,
        "isActive": item.is_active,
        "tags": tags_by_kind,
        "availabilityStatus": item.status_entry.availability_status.value if item.status_entry else None,
        "statusNote": item.status_entry.note if item.status_entry else None,
    }


def serialize_outfit(outfit: Outfit) -> dict:
    items = []
    for link in sorted(outfit.items, key=lambda value: value.sort_order):
        items.append({"role": link.role.value, "item": serialize_item(link.item)})
    generated_results = enrich_generated_results_for_output(outfit.metadata_json)
    selected_image_path = selected_result_image_path(outfit.metadata_json)
    return {
        "id": outfit.id,
        "storeId": outfit.store_id,
        "title": outfit.title,
        "heroImagePath": outfit.hero_image_path,
        "heroImageUrl": asset_url(outfit.hero_image_path),
        "generatedResults": generated_results,
        "selectedResultImagePath": selected_image_path,
        "selectedResultImageUrl": asset_url(selected_image_path),
        "summaryTags": outfit.summary_tags,
        "status": outfit.status.value,
        "priorityRank": outfit.priority_rank,
        "metadata": outfit.metadata_json,
        "createdBy": outfit.created_by,
        "publishedAt": outfit.published_at.isoformat() if outfit.published_at else None,
        "items": items,
        "tags": [{"id": link.tag.id, "slug": link.tag.slug, "label": link.tag.label, "kind": link.tag.kind.value} for link in outfit.tags],
    }
