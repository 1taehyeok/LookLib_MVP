from __future__ import annotations

import csv
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from slugify import slugify

from .enums import Gender, ItemCategory, TagKind


TAG_SPLIT_RE = re.compile(r"\s*;\s*")


@dataclass
class ParsedCatalogRow:
    source_item_id: str
    category: ItemCategory
    sub_category: str
    gender: Gender
    fit: str
    color_tone: str
    source_image_url: str
    temperature_min_c: int
    temperature_max_c: int
    season_bucket: str
    mood_tags: list[tuple[str, str]]
    tpo_tags: list[tuple[str, str]]
    source_row_hash: str
    raw_row: dict[str, str]


def parse_temperature_range(raw: str) -> tuple[int, int]:
    cleaned = raw.strip().removeprefix("[").removesuffix("]")
    parts = [part.strip() for part in cleaned.split(",")]
    if len(parts) != 2:
        raise ValueError(f"Invalid temperature_range: {raw}")
    lower, upper = int(parts[0]), int(parts[1])
    if lower > upper:
        raise ValueError(f"temperature_range min greater than max: {raw}")
    return lower, upper


def normalize_tags(raw: str) -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    for part in TAG_SPLIT_RE.split(raw.strip()):
        if not part:
            continue
        label = part.strip()
        slug = slugify(label, lowercase=True)
        if slug:
            result.append((slug, label))
    return list(dict.fromkeys(result))


def derive_season_bucket(lower: int, upper: int) -> str:
    if upper <= 15:
        return "winter"
    if lower >= 24:
        return "summer"
    return "spring_fall"


def row_hash(row: dict[str, str]) -> str:
    digest = hashlib.sha256()
    for key in sorted(row):
        digest.update(key.encode("utf-8"))
        digest.update(b"=")
        digest.update(str(row[key]).encode("utf-8"))
        digest.update(b";")
    return digest.hexdigest()


def parse_row(row: dict[str, str]) -> ParsedCatalogRow:
    lower, upper = parse_temperature_range(row["temperature_range"])
    return ParsedCatalogRow(
        source_item_id=row["item_id"].strip(),
        category=ItemCategory(row["category"].strip().lower()),
        sub_category=row["sub_category"].strip().lower(),
        gender=Gender(row["gender"].strip().lower()),
        fit=row["fit"].strip().lower(),
        color_tone=row["color_tone"].strip().lower(),
        source_image_url=row["url"].strip(),
        temperature_min_c=lower,
        temperature_max_c=upper,
        season_bucket=derive_season_bucket(lower, upper),
        mood_tags=normalize_tags(row["mood"]),
        tpo_tags=normalize_tags(row["TPO"]),
        source_row_hash=row_hash(row),
        raw_row=row,
    )


def load_catalog_rows(csv_path: Path) -> list[ParsedCatalogRow]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return [parse_row(row) for row in reader]


def tag_pairs(parsed: ParsedCatalogRow) -> list[tuple[TagKind, str, str]]:
    return (
        [(TagKind.MOOD, slug, label) for slug, label in parsed.mood_tags]
        + [(TagKind.TPO, slug, label) for slug, label in parsed.tpo_tags]
    )
