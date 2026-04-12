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
  operatingName: string | null;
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
  stockCount: number | null;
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
  item: ItemRecord & {
    localImageUrl: string | null;
  };
};

export type OutfitModelSettings = {
  gender: "male" | "female" | "unisex";
  pose: "front" | "three-quarter" | "walking" | "sitting";
  background: "studio" | "store" | "outdoor";
  styleTone: "basic" | "editorial" | "soft" | "street";
};

export type GeneratedImageStatus = "candidate" | "selected" | "excluded";

export type GeneratedImageRecord = {
  id: string;
  imagePath: string | null;
  imageUrl: string | null;
  status: GeneratedImageStatus;
};

export type OutfitRecord = {
  id: string;
  storeId: string;
  title: string;
  heroImagePath: string | null;
  heroImageUrl: string | null;
  generatedResults: GeneratedImageRecord[];
  selectedResultImagePath: string | null;
  selectedResultImageUrl: string | null;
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

export type RecommendationCandidatesRequest = {
  topItemId?: string;
  bottomItemId?: string;
  outerItemId?: string;
  targetRole?: "bottom" | "outer";
  q?: string;
  gender?: Array<"male" | "female" | "unisex">;
  mood?: string[];
  tpo?: string[];
  colorTone?: string[];
  excludeItemIds?: string[];
  limit?: number;
};

export type RecommendationCandidateRecord = {
  item: ItemDto;
  score: number;
  matchReasons: string[];
};

export type RecommendationCandidatesResponse = {
  targetRole: "bottom" | "outer";
  appliedRules: string[];
  summaryTagsSuggestion: string[];
  candidates: RecommendationCandidateRecord[];
};

export type ComposePreviewRequest = {
  topItemId: string;
  bottomItemId: string;
  outerItemId?: string;
  modelSettings?: Partial<OutfitModelSettings>;
};

export type ComposePreviewResponse = {
  compositeImagePath: string;
  compositeImageUrl: string;
  poseLabel: string;
};

export type GenerateResultsRequest = {
  topItemId: string;
  bottomItemId: string;
  outerItemId?: string;
  modelSettings?: Partial<OutfitModelSettings>;
  promptText?: string;
  summaryTags?: string[];
  variantCount?: number;
};

export type GenerateResultsResponse = {
  compositeImagePath: string;
  compositeImageUrl: string;
  promptText: string;
  results: GeneratedImageRecord[];
};

export type TagDto = TagSummary;
export type ItemDto = ItemRecord & {
  localImageUrl: string | null;
};
export type OutfitListItemDto = OutfitRecord;
export type OutfitDetailDto = OutfitRecord;
export type InsightsSummaryDto = InsightsSummary;

export type AdminBuilderItemQuery = {
  role?: "top" | "bottom" | "outer";
  category?: "top" | "bottom" | "outer";
  q?: string;
  gender?: Array<"male" | "female" | "unisex">;
  mood?: string[];
  tpo?: string[];
  colorTone?: string[];
  excludeItemIds?: string[];
  limit?: number;
};

export type AdminItemQuery = AdminBuilderItemQuery;
export type RecommendationCandidate = RecommendationCandidateRecord;
export type RecommendationResponse = RecommendationCandidatesResponse;
export type OutfitGeneratedResultDto = GeneratedImageRecord;
