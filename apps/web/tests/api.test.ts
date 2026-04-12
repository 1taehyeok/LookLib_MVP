import { api, assetUrl } from "../lib/api";

describe("assetUrl", () => {
  const originalAssetBaseUrl = process.env.NEXT_PUBLIC_ASSET_BASE_URL;

  beforeEach(() => {
    process.env.NEXT_PUBLIC_ASSET_BASE_URL = "http://127.0.0.1:8000";
  });

  afterEach(() => {
    process.env.NEXT_PUBLIC_ASSET_BASE_URL = originalAssetBaseUrl;
    vi.restoreAllMocks();
  });

  it("prefixes API-hosted asset paths", () => {
    expect(assetUrl("/assets/catalog-images/1116155.jpg")).toBe("http://127.0.0.1:8000/assets/catalog-images/1116155.jpg");
    expect(assetUrl("storage/catalog-images/1116155.jpg")).toBe("http://127.0.0.1:8000/assets/catalog-images/1116155.jpg");
    expect(assetUrl("1116155.jpg")).toBe("http://127.0.0.1:8000/assets/catalog-images/1116155.jpg");
  });

  it("serializes admin item filter params", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ items: [] }),
    });
    global.fetch = fetchMock as unknown as typeof fetch;

    await api.adminItems({
      role: "bottom",
      gender: ["female"],
      mood: ["casual"],
      tpo: ["office"],
      colorTone: ["neutral"],
      excludeItemIds: ["item-1"],
      limit: 8,
    });

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/admin/items?"),
      expect.objectContaining({ cache: "no-store" }),
    );
    const url = String(fetchMock.mock.calls[0]?.[0]);
    expect(url).toContain("role=bottom");
    expect(url).toContain("gender=female");
    expect(url).toContain("mood=casual");
    expect(url).toContain("tpo=office");
    expect(url).toContain("colorTone=neutral");
    expect(url).toContain("excludeItemIds=item-1");
    expect(url).toContain("limit=8");
  });

  it("posts compose-preview and generate-results payloads", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          compositeImagePath: "storage/outfits/workbench/preview/composite.png",
          compositeImageUrl: "/assets/outfits/workbench/preview/composite.png",
          poseLabel: "정면 포즈",
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          compositeImagePath: "storage/outfits/workbench/generated/composite.png",
          compositeImageUrl: "/assets/outfits/workbench/generated/composite.png",
          promptText: "generated prompt",
          results: [],
        }),
      });
    global.fetch = fetchMock as unknown as typeof fetch;

    await api.composePreview({
      topItemId: "top-1",
      bottomItemId: "bottom-1",
      modelSettings: { pose: "front" },
    });
    await api.generateOutfitResults({
      topItemId: "top-1",
      bottomItemId: "bottom-1",
      promptText: "custom prompt",
      variantCount: 4,
    });

    expect(String(fetchMock.mock.calls[0]?.[0])).toContain("/admin/outfits/compose-preview");
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(
      expect.objectContaining({
        method: "POST",
        cache: "no-store",
      }),
    );
    expect(String(fetchMock.mock.calls[0]?.[1]?.body)).toContain('"topItemId":"top-1"');

    expect(String(fetchMock.mock.calls[1]?.[0])).toContain("/admin/outfits/generate-results");
    expect(fetchMock.mock.calls[1]?.[1]).toEqual(
      expect.objectContaining({
        method: "POST",
        cache: "no-store",
      }),
    );
    expect(String(fetchMock.mock.calls[1]?.[1]?.body)).toContain('"promptText":"custom prompt"');
    expect(String(fetchMock.mock.calls[1]?.[1]?.body)).toContain('"variantCount":4');
  });

  it("patches outfit drafts", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ id: "outfit-1" }),
    });
    global.fetch = fetchMock as unknown as typeof fetch;

    await api.patchOutfit("outfit-1", {
      title: "테스트 코디",
      topItemId: "top-1",
      bottomItemId: "bottom-1",
      heroImagePath: "storage/outfits/outfit-1/composite.png",
      summaryTags: ["Casual"],
      metadata: { workbenchMode: "ai" },
    });

    expect(String(fetchMock.mock.calls[0]?.[0])).toContain("/admin/outfits/outfit-1");
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(
      expect.objectContaining({
        method: "PATCH",
      }),
    );
    expect(String(fetchMock.mock.calls[0]?.[1]?.body)).toContain('"workbenchMode":"ai"');
  });
});
