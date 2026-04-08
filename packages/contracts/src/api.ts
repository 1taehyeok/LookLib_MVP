export const EVENT_TYPES = [
  "feed_view",
  "filter_apply",
  "outfit_open",
  "location_lookup",
  "interest",
  "rating",
] as const;

export type EventType = (typeof EVENT_TYPES)[number];

export type AvailabilityStatus = "available" | "low" | "out";
export type OutfitStatus = "draft" | "published" | "archived";

export interface TagDto {
  id: string;
  kind: "mood" | "tpo";
  slug: string;
  label: string;
}

export interface ItemDto {
  id: string;
  sourceItemId: string;
  category: "top" | "bottom" | "outer";
  subCategory: string;
  gender: "male" | "female" | "unisex";
  fit: string;
  colorTone: string;
  localImageUrl: string | null;
  displayZone: string | null;
  displayRack: string | null;
  displayNote: string | null;
  availabilityStatus: AvailabilityStatus;
  manualMetadata: Record<string, unknown>;
  tags: TagDto[];
}

export interface OutfitListItemDto {
  id: string;
  title: string;
  heroImageUrl: string | null;
  summaryTags: string[];
  status: OutfitStatus;
  priorityRank: number;
  metadata: Record<string, unknown>;
}

export interface OutfitDetailDto extends OutfitListItemDto {
  items: Array<ItemDto & { role: "top" | "bottom" | "outer" }>;
}

export interface InsightsSummaryDto {
  publishedOutfitCount: number;
  draftOutfitCount: number;
  activeItemCount: number;
  lowStockCount: number;
  outOfStockCount: number;
  eventCounts: Record<string, number>;
  attributionCandidateCount: number;
}
