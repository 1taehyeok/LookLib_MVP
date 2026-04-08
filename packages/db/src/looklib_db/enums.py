from __future__ import annotations

from enum import StrEnum


class StoreStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ItemCategory(StrEnum):
    TOP = "top"
    BOTTOM = "bottom"
    OUTER = "outer"


class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"
    UNISEX = "unisex"


class ImageDownloadStatus(StrEnum):
    PENDING = "pending"
    DOWNLOADED = "downloaded"
    FAILED = "failed"


class TagKind(StrEnum):
    MOOD = "mood"
    TPO = "tpo"


class OutfitStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class AvailabilityStatus(StrEnum):
    AVAILABLE = "available"
    LOW = "low"
    OUT = "out"


class SessionChannel(StrEnum):
    TABLET = "tablet"
    QR_WEB = "qr_web"


class EventType(StrEnum):
    FEED_VIEW = "feed_view"
    FILTER_APPLY = "filter_apply"
    OUTFIT_OPEN = "outfit_open"
    LOCATION_LOOKUP = "location_lookup"
    INTEREST = "interest"
    RATING = "rating"


class IngestionStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
