export type TagSummary = {
  id: string;
  slug: string;
  label: string;
  kind?: "mood" | "tpo";
};

export type ItemRecord = {
  id: string;
  storeId: string;
  sourceItemId: string;
  category: "top" | "bottom" | "outer";
  subCategory: string;
  gender: "male" | "female" | "unisex";
  fit: string;
  colorTone: string;
  sourceImageUrl: string;
  imageUrl: string;
  localImagePath: string | null;
  imageDownloadStatus: "pending" | "downloaded" | "failed";
  temperatureRange: [number, number];
  seasonBucket: string;
  displayZone: string | null;
  displayRack: string | null;
  displayNote: string | null;
  manualMetadata: Record<string, unknown>;
  isActive: boolean;
  tags: {
    mood: TagSummary[];
    tpo: TagSummary[];
  };
  availabilityStatus: "available" | "low" | "out" | null;
  statusNote: string | null;
};

export type OutfitItemRecord = {
  role: "top" | "bottom" | "outer";
  item: ItemRecord;
};

export type OutfitRecord = {
  id: string;
  storeId: string;
  title: string;
  heroImagePath: string | null;
  heroImageUrl: string | null;
  summaryTags: string[];
  status: "draft" | "published" | "archived";
  priorityRank: number;
  metadata: Record<string, unknown>;
  createdBy: string | null;
  publishedAt: string | null;
  items: OutfitItemRecord[];
  tags: TagSummary[];
};

export type InsightsSummary = {
  publishedOutfitCount: number;
  draftOutfitCount: number;
  lowStockCount: number;
  attributionCandidateCount: number;
  locationLookupCount: number;
  interestCount: number;
  ratingCount: number;
};

export type TagDto = TagSummary;
export type ItemDto = ItemRecord & {
  localImageUrl: string | null;
};
export type OutfitListItemDto = OutfitRecord;
export type OutfitDetailDto = OutfitRecord;
export type InsightsSummaryDto = InsightsSummary;
