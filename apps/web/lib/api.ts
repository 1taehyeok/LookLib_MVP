import type {
  AdminBuilderItemQuery,
  ComposePreviewRequest,
  ComposePreviewResponse,
  GenerateResultsRequest,
  GenerateResultsResponse,
  InsightsSummaryDto,
  ItemDto,
  OutfitDetailDto,
  OutfitGeneratedResultDto,
  OutfitModelSettings,
  OutfitListItemDto,
  RecommendationResponse,
  TagDto,
} from "@looklib/contracts";

export type {
  AdminBuilderItemQuery,
  ComposePreviewRequest,
  ComposePreviewResponse,
  GenerateResultsRequest,
  GenerateResultsResponse,
  InsightsSummaryDto,
  ItemDto,
  OutfitDetailDto,
  OutfitGeneratedResultDto,
  OutfitModelSettings,
  OutfitListItemDto,
  RecommendationResponse,
};

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
export const ASSET_BASE_URL = process.env.NEXT_PUBLIC_ASSET_BASE_URL ?? API_BASE_URL;

const ADMIN_TOKEN_KEY = "looklib-admin-token";
const TABLET_SESSION_KEY = "looklib-tablet-session";

export function getAdminToken() {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(ADMIN_TOKEN_KEY);
}

export function setAdminToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem(ADMIN_TOKEN_KEY, token);
  else window.localStorage.removeItem(ADMIN_TOKEN_KEY);
}

export function getTabletSessionId() {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TABLET_SESSION_KEY);
}

export function setTabletSessionId(sessionId: string | null) {
  if (typeof window === "undefined") return;
  if (sessionId) window.localStorage.setItem(TABLET_SESSION_KEY, sessionId);
  else window.localStorage.removeItem(TABLET_SESSION_KEY);
}

export function assetUrl(path: string | null | undefined) {
  if (!path) return "/looklib-logo.png";
  const base = ASSET_BASE_URL.replace(/\/$/, "");
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  if (path.startsWith("/assets/")) return `${base}${path}`;
  if (path.startsWith("assets/")) return `${base}/${path}`;
  if (path.startsWith("storage/")) return `${base}/assets/${path.slice("storage/".length)}`;
  if (!path.startsWith("/") && !path.includes("/")) return `${base}/assets/catalog-images/${path}`;
  return path.startsWith("/") ? path : `/${path}`;
}

async function request<T>(path: string, init?: RequestInit, admin = false): Promise<T> {
  const headers = new Headers(init?.headers);
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (admin) {
    const token = getAdminToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }
  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers, cache: "no-store" });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<T>;
}

export async function apiFetch<T>(path: string, init?: RequestInit, admin = false): Promise<T> {
  return request<T>(path, init, admin);
}

function buildAdminItemsQuery(params?: AdminBuilderItemQuery) {
  const query = new URLSearchParams();
  if (!params) return "";
  if (params.role) query.set("role", params.role);
  if (params.category) query.set("category", params.category);
  if (params.q) query.set("q", params.q);
  for (const value of params.gender ?? []) query.append("gender", value);
  for (const value of params.mood ?? []) query.append("mood", value);
  for (const value of params.tpo ?? []) query.append("tpo", value);
  for (const value of params.colorTone ?? []) query.append("colorTone", value);
  for (const value of params.excludeItemIds ?? []) query.append("excludeItemIds", value);
  if (params.limit) query.set("limit", String(params.limit));
  return query.toString();
}

export const api = {
  login(username: string, password: string) {
    return request<{ token: string }>("/admin/session/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
  },
  insights() {
    return request<InsightsSummaryDto>("/admin/insights/summary", undefined, true);
  },
  async adminItems(params?: AdminBuilderItemQuery) {
    const query = buildAdminItemsQuery(params);
    const payload = await request<{ items: ItemDto[] }>(`/admin/items${query ? `?${query}` : ""}`, undefined, true);
    return payload.items;
  },
  updateItem(itemId: string, payload: {
    operatingName?: string | null;
    displayZone?: string | null;
    displayRack?: string | null;
    displayNote?: string | null;
    stockCount?: number | null;
    manualMetadata?: Record<string, unknown> | null;
    isActive?: boolean;
  }) {
    return request<ItemDto>(`/admin/items/${itemId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }, true);
  },
  updateItemLocation(itemId: string, payload: { displayZone: string; displayRack: string; displayNote?: string | null }) {
    return request<ItemDto>(`/admin/items/${itemId}/location`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }, true);
  },
  updateItemStatus(itemId: string, payload: { availabilityStatus?: "available" | "low" | "out"; stockCount?: number | null; note?: string | null }) {
    return request<ItemDto>(`/admin/items/${itemId}/status`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }, true);
  },
  async adminOutfits() {
    const payload = await request<{ outfits: OutfitListItemDto[] }>("/admin/outfits", undefined, true);
    return payload.outfits;
  },
  createOutfit(payload: {
    title: string;
    topItemId: string;
    bottomItemId: string;
    outerItemId?: string;
    heroImagePath?: string | null;
    summaryTags?: string[];
    status?: "draft" | "published" | "archived";
    priorityRank?: number;
    metadata?: Record<string, unknown>;
  }) {
    return request<OutfitDetailDto>("/admin/outfits", {
      method: "POST",
      body: JSON.stringify(payload),
    }, true);
  },
  patchOutfit(outfitId: string, payload: {
    title: string;
    topItemId: string;
    bottomItemId: string;
    outerItemId?: string;
    heroImagePath?: string | null;
    summaryTags?: string[];
    status?: "draft" | "published" | "archived";
    priorityRank?: number;
    metadata?: Record<string, unknown>;
  }) {
    return request<OutfitDetailDto>(`/admin/outfits/${outfitId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }, true);
  },
  publishOutfit(outfitId: string) {
    return request<OutfitDetailDto>(`/admin/outfits/${outfitId}/publish`, { method: "POST" }, true);
  },
  composePreview(payload: ComposePreviewRequest) {
    return request<ComposePreviewResponse>("/admin/outfits/compose-preview", {
      method: "POST",
      body: JSON.stringify(payload),
    }, true);
  },
  generateOutfitResults(payload: GenerateResultsRequest) {
    return request<GenerateResultsResponse>("/admin/outfits/generate-results", {
      method: "POST",
      body: JSON.stringify(payload),
    }, true);
  },
  recommendationCandidates(payload: {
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
  }) {
    return request<RecommendationResponse>("/admin/outfits/recommendation-candidates", {
      method: "POST",
      body: JSON.stringify(payload),
    }, true);
  },
  async reorderOutfits(orderedIds: string[]) {
    const payload = await request<{ outfits: OutfitListItemDto[] }>("/admin/outfits/reorder", {
      method: "POST",
      body: JSON.stringify({ orderedIds }),
    }, true);
    return payload.outfits;
  },
  tabletSession(channel: "tablet" | "qr_web" = "tablet") {
    return request<{ sessionId: string; channel: "tablet" | "qr_web" }>("/tablet/session/start", {
      method: "POST",
      body: JSON.stringify({ channel }),
    });
  },
  tabletFilters() {
    return request<{ moods: TagDto[]; tpos: TagDto[] }>("/tablet/filters");
  },
  async tabletOutfits(params?: { mood?: string; tpo?: string }) {
    const query = new URLSearchParams();
    if (params?.mood) query.set("mood", params.mood);
    if (params?.tpo) query.set("tpo", params.tpo);
    const payload = await request<{ outfits: OutfitListItemDto[] }>(`/tablet/outfits${query.toString() ? `?${query.toString()}` : ""}`);
    return payload.outfits;
  },
  tabletOutfit(outfitId: string) {
    return request<OutfitDetailDto>(`/tablet/outfits/${outfitId}`);
  },
  itemLocation(itemId: string) {
    return request<{ itemId: string; displayZone: string | null; displayRack: string | null; displayNote: string | null }>(
      `/tablet/items/${itemId}/location`
    );
  },
  createEvent(payload: {
    sessionId: string;
    eventType: "feed_view" | "filter_apply" | "outfit_open" | "location_lookup" | "interest" | "rating";
    outfitId?: string;
    itemId?: string;
    eventValue?: Record<string, unknown>;
  }) {
    return request("/tablet/events", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
