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
    operating_name: str | None = Field(default=None, validation_alias=AliasChoices("operatingName", "operating_name"))
    stock_count: int | None = Field(default=None, ge=0, validation_alias=AliasChoices("stockCount", "stock_count"))
    manual_metadata: dict[str, Any] | None = Field(default=None, validation_alias=AliasChoices("manualMetadata", "manual_metadata"))
    is_active: bool | None = Field(default=None, validation_alias=AliasChoices("isActive", "is_active"))


class ItemStatusPatchRequest(ApiModel):
    availability_status: Literal["available", "low", "out"] | None = Field(
        default=None,
        validation_alias=AliasChoices("availabilityStatus", "availability_status"),
    )
    stock_count: int | None = Field(default=None, ge=0, validation_alias=AliasChoices("stockCount", "stock_count"))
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


class RecommendationCandidatesRequest(ApiModel):
    top_item_id: str | None = Field(default=None, validation_alias=AliasChoices("topItemId", "top_item_id"))
    bottom_item_id: str | None = Field(default=None, validation_alias=AliasChoices("bottomItemId", "bottom_item_id"))
    outer_item_id: str | None = Field(default=None, validation_alias=AliasChoices("outerItemId", "outer_item_id"))
    target_role: Literal["bottom", "outer"] | None = Field(
        default=None,
        validation_alias=AliasChoices("targetRole", "target_role"),
    )
    exclude_item_ids: list[str] = Field(
        default_factory=list, validation_alias=AliasChoices("excludeItemIds", "exclude_item_ids")
    )
    q: str | None = None
    gender: list[Literal["male", "female", "unisex"]] = Field(default_factory=list)
    mood: list[str] = Field(default_factory=list)
    tpo: list[str] = Field(default_factory=list)
    color_tone: list[str] = Field(default_factory=list, validation_alias=AliasChoices("colorTone", "color_tone"))
    limit: int = Field(default=8, ge=1, le=24)


class ComposePreviewRequest(ApiModel):
    top_item_id: str = Field(validation_alias=AliasChoices("topItemId", "top_item_id"))
    bottom_item_id: str = Field(validation_alias=AliasChoices("bottomItemId", "bottom_item_id"))
    outer_item_id: str | None = Field(default=None, validation_alias=AliasChoices("outerItemId", "outer_item_id"))
    model_settings: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("modelSettings", "model_settings"),
    )


class GenerateResultsRequest(ApiModel):
    top_item_id: str = Field(validation_alias=AliasChoices("topItemId", "top_item_id"))
    bottom_item_id: str = Field(validation_alias=AliasChoices("bottomItemId", "bottom_item_id"))
    outer_item_id: str | None = Field(default=None, validation_alias=AliasChoices("outerItemId", "outer_item_id"))
    model_settings: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("modelSettings", "model_settings"),
    )
    prompt_text: str | None = Field(default=None, validation_alias=AliasChoices("promptText", "prompt_text"))
    summary_tags: list[str] = Field(default_factory=list, validation_alias=AliasChoices("summaryTags", "summary_tags"))
    variant_count: int = Field(default=4, ge=1, le=6, validation_alias=AliasChoices("variantCount", "variant_count"))


class TabletSessionRequest(ApiModel):
    channel: Literal["tablet", "qr_web"] = "tablet"


class EventCreateRequest(ApiModel):
    session_id: str = Field(validation_alias=AliasChoices("sessionId", "session_id"))
    event_type: Literal["feed_view", "filter_apply", "outfit_open", "location_lookup", "interest", "rating"] = Field(validation_alias=AliasChoices("eventType", "event_type"))
    outfit_id: str | None = Field(default=None, validation_alias=AliasChoices("outfitId", "outfit_id"))
    item_id: str | None = Field(default=None, validation_alias=AliasChoices("itemId", "item_id"))
    event_value: dict[str, Any] = Field(default_factory=dict, validation_alias=AliasChoices("eventValue", "event_value"))
