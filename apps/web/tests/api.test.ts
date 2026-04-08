import { assetUrl } from "../lib/api";

describe("assetUrl", () => {
  const originalAssetBaseUrl = process.env.NEXT_PUBLIC_ASSET_BASE_URL;

  beforeEach(() => {
    process.env.NEXT_PUBLIC_ASSET_BASE_URL = "http://127.0.0.1:8000";
  });

  afterEach(() => {
    process.env.NEXT_PUBLIC_ASSET_BASE_URL = originalAssetBaseUrl;
  });

  it("prefixes API-hosted asset paths", () => {
    expect(assetUrl("/assets/catalog-images/1116155.jpg")).toBe("http://127.0.0.1:8000/assets/catalog-images/1116155.jpg");
    expect(assetUrl("storage/catalog-images/1116155.jpg")).toBe("http://127.0.0.1:8000/assets/catalog-images/1116155.jpg");
    expect(assetUrl("1116155.jpg")).toBe("http://127.0.0.1:8000/assets/catalog-images/1116155.jpg");
  });
});
