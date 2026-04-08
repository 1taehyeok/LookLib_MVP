from __future__ import annotations

from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class ApiModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)


class LoginRequest(ApiModel):
    username: str
    password: str


class ItemPatchRequest(ApiModel):
    display_zone: str | None = Field(default=None, validation_alias=AliasChoices("displayZone", "display_zone"))
    display_rack: str | None = Field(default=None, validation_alias=AliasChoices("displayRack", "display_rack"))
    display_note: str | None = Field(default=None, validation_alias=AliasChoices("displayNote", "display_note"))
    manual_metadata: dict[str, Any] | None = Field(default=None, validation_alias=AliasChoices("manualMetadata", "manual_metadata"))
    is_active: bool | None = Field(default=None, validation_alias=AliasChoices("isActive", "is_active"))


class ItemStatusPatchRequest(ApiModel):
    availability_status: Literal["available", "low", "out"] = Field(validation_alias=AliasChoices("availabilityStatus", "availability_status"))
    note: str | None = None


class ItemLocationPatchRequest(ApiModel):
    display_zone: str | None = Field(default=None, validation_alias=AliasChoices("displayZone", "display_zone"))
    display_rack: str | None = Field(default=None, validation_alias=AliasChoices("displayRack", "display_rack"))
    display_note: str | None = Field(default=None, validation_alias=AliasChoices("displayNote", "display_note"))


class OutfitUpsertRequest(ApiModel):
    title: str
    top_item_id: str = Field(validation_alias=AliasChoices("topItemId", "top_item_id"))
    bottom_item_id: str = Field(validation_alias=AliasChoices("bottomItemId", "bottom_item_id"))
    outer_item_id: str | None = Field(default=None, validation_alias=AliasChoices("outerItemId", "outer_item_id"))
    hero_image_path: str | None = Field(default=None, validation_alias=AliasChoices("heroImagePath", "hero_image_path"))
    summary_tags: list[str] = Field(default_factory=list, validation_alias=AliasChoices("summaryTags", "summary_tags"))
    status: Literal["draft", "published", "archived"] = "draft"
    priority_rank: int = Field(default=0, validation_alias=AliasChoices("priorityRank", "priority_rank"))
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReorderRequest(ApiModel):
    outfit_ids: list[str] = Field(validation_alias=AliasChoices("orderedIds", "outfit_ids"))


class TabletSessionRequest(ApiModel):
    channel: Literal["tablet", "qr_web"] = "tablet"


class EventCreateRequest(ApiModel):
    session_id: str = Field(validation_alias=AliasChoices("sessionId", "session_id"))
    event_type: Literal["feed_view", "filter_apply", "outfit_open", "location_lookup", "interest", "rating"] = Field(validation_alias=AliasChoices("eventType", "event_type"))
    outfit_id: str | None = Field(default=None, validation_alias=AliasChoices("outfitId", "outfit_id"))
    item_id: str | None = Field(default=None, validation_alias=AliasChoices("itemId", "item_id"))
    event_value: dict[str, Any] = Field(default_factory=dict, validation_alias=AliasChoices("eventValue", "event_value"))
