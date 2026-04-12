import type { ReactNode } from "react";

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

const { mockApi } = vi.hoisted(() => ({
  mockApi: {
    adminItems: vi.fn(),
    adminOutfits: vi.fn(),
    composePreview: vi.fn(),
    generateOutfitResults: vi.fn(),
    createOutfit: vi.fn(),
    patchOutfit: vi.fn(),
    publishOutfit: vi.fn(),
    recommendationCandidates: vi.fn(),
  },
}));

vi.mock("@/components/admin-gate", () => ({
  AdminGate: ({ children }: { children(token: string): ReactNode }) => <>{children("token")}</>,
}));

vi.mock("@/lib/api", () => ({
  api: mockApi,
  assetUrl: (path: string | null | undefined) => path ?? "/looklib-logo.png",
}));

import AdminOutfitsPage from "../app/admin/outfits/page";

function makeItem(overrides: Partial<any>) {
  return {
    id: "item-1",
    storeId: "store-1",
    sourceItemId: "SRC-001",
    operatingName: "Operating name",
    category: "top",
    subCategory: "Shirt",
    gender: "female",
    fit: "regular",
    colorTone: "neutral",
    sourceImageUrl: "/source.jpg",
    imageUrl: "/image.jpg",
    localImagePath: "storage/catalog/item.jpg",
    localImageUrl: "/assets/catalog/item.jpg",
    imageDownloadStatus: "downloaded",
    temperatureRange: [16, 24],
    seasonBucket: "spring",
    displayZone: "Front Zone",
    displayRack: "A-01",
    displayNote: "Front feature",
    stockCount: 6,
    manualMetadata: {},
    isActive: true,
    tags: {
      mood: [{ id: "mood-1", slug: "casual", label: "Casual", kind: "mood" }],
      tpo: [{ id: "tpo-1", slug: "work", label: "Work", kind: "tpo" }],
    },
    availabilityStatus: "available",
    statusNote: null,
    ...overrides,
  };
}

describe("admin outfit AI workbench", () => {
  const topItems = Array.from({ length: 12 }, (_, index) =>
    makeItem({
      id: `top-${index + 1}`,
      sourceItemId: `TOP-${String(index + 1).padStart(3, "0")}`,
      operatingName: `Utility Shirt ${index + 1}`,
      category: "top",
      subCategory: "Shirt",
    }),
  );

  const items = [
    ...topItems,
    makeItem({ id: "bottom-1", sourceItemId: "BOTTOM-001", operatingName: "Straight Trousers", category: "bottom", subCategory: "Trousers" }),
    makeItem({
      id: "outer-1",
      sourceItemId: "OUTER-001",
      operatingName: "Soft Trench",
      category: "outer",
      subCategory: "Trench",
      stockCount: 1,
      availabilityStatus: "low",
    }),
  ];

  const libraryOutfit = {
    id: "outfit-1",
    storeId: "store-1",
    title: "기존 코디",
    heroImagePath: "storage/outfits/outfit-1/composite.png",
    heroImageUrl: "/assets/outfits/outfit-1/composite.png",
    generatedResults: [
      {
        id: "result-1",
        imagePath: "storage/outfits/outfit-1/generated/result-1.png",
        imageUrl: "/assets/outfits/outfit-1/generated/result-1.png",
        status: "selected",
      },
      {
        id: "result-2",
        imagePath: "storage/outfits/outfit-1/generated/result-2.png",
        imageUrl: "/assets/outfits/outfit-1/generated/result-2.png",
        status: "candidate",
      },
    ],
    selectedResultImagePath: "storage/outfits/outfit-1/generated/result-1.png",
    selectedResultImageUrl: "/assets/outfits/outfit-1/generated/result-1.png",
    summaryTags: ["Casual", "Work"],
    status: "draft",
    priorityRank: 1,
    metadata: {
      workbenchMode: "ai",
      modelSettings: {
        gender: "female",
        pose: "walking",
        background: "studio",
        styleTone: "basic",
      },
      promptText: "기존 생성 프롬프트",
      selectedResultId: "result-1",
    },
    createdBy: "admin",
    publishedAt: null,
    items: [
      { role: "top", item: items[0] },
      { role: "bottom", item: items[12] },
      { role: "outer", item: items[13] },
    ],
    tags: [],
  };

  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.clear();

    mockApi.adminItems.mockResolvedValue(items);
    mockApi.adminOutfits.mockResolvedValue([libraryOutfit]);
    mockApi.composePreview.mockResolvedValue({
      compositeImagePath: "storage/outfits/workbench/preview/composite.png",
      compositeImageUrl: "/assets/outfits/workbench/preview/composite.png",
      poseLabel: "전면 포즈",
    });
    mockApi.generateOutfitResults.mockResolvedValue({
      compositeImagePath: "storage/outfits/workbench/generated/composite.png",
      compositeImageUrl: "/assets/outfits/workbench/generated/composite.png",
      promptText: "기존 생성 프롬프트",
      results: [
        {
          id: "result-1",
          imagePath: "storage/outfits/workbench/generated/result-1.png",
          imageUrl: "/assets/outfits/workbench/generated/result-1.png",
          status: "candidate",
        },
        {
          id: "result-2",
          imagePath: "storage/outfits/workbench/generated/result-2.png",
          imageUrl: "/assets/outfits/workbench/generated/result-2.png",
          status: "candidate",
        },
      ],
    });
    mockApi.createOutfit.mockResolvedValue({ id: "outfit-new" });
    mockApi.patchOutfit.mockResolvedValue({ id: "outfit-1" });
    mockApi.publishOutfit.mockResolvedValue({ id: "outfit-new" });
    mockApi.recommendationCandidates.mockImplementation(async ({ targetRole }: { targetRole?: "bottom" | "outer" }) => {
      if (targetRole === "outer") {
        return {
          targetRole: "outer",
          appliedRules: ["role"],
          summaryTagsSuggestion: ["Layered"],
          candidates: [{ item: items[13], score: 6.25, matchReasons: ["shared tags: casual", "last-piece stock"] }],
        };
      }
      return {
        targetRole: "bottom",
        appliedRules: ["role"],
        summaryTagsSuggestion: ["Casual", "Work"],
        candidates: [{ item: items[12], score: 8.5, matchReasons: ["shared tags: casual", "temperature compatible"] }],
      };
    });
  });

  it("shows the compact workbench shell and a dense first-page product grid", async () => {
    const { container } = render(<AdminOutfitsPage />);

    expect(await screen.findByTestId("builder-panel")).toBeInTheDocument();
    expect(screen.getByTestId("builder-tab")).toHaveAttribute("aria-selected", "true");
    expect(screen.getByTestId("library-tab")).toBeInTheDocument();
    expect(screen.getByTestId("model-settings-summary")).toBeInTheDocument();
    expect(screen.queryByTestId("prompt-panel")).not.toBeInTheDocument();
    expect(screen.getByTestId("candidate-grid")).toBeVisible();
    expect(screen.getByTestId("preview-panel")).toBeVisible();
    expect(screen.getByTestId("preview-panel")).toHaveAttribute("data-preview-mode", "compact");
    expect(screen.getByTestId("generate-results-button")).toBeDisabled();
    expect(screen.getByTestId("slot-top")).toBeInTheDocument();
    expect(screen.getByTestId("slot-bottom")).toBeInTheDocument();
    expect(screen.getByTestId("slot-outer")).toBeInTheDocument();
    expect(screen.getByTestId("candidate-count")).toHaveTextContent("상의 후보 12개");

    expect(container.querySelectorAll("[data-testid^='candidate-card-']")).toHaveLength(12);
  });

  it("falls back to slot-wide candidates when filters over-constrain the list", async () => {
    const { container } = render(<AdminOutfitsPage />);

    expect(await screen.findByTestId("builder-panel")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("filter-gender"), { target: { value: "male" } });

    await waitFor(() => {
      expect(screen.getByTestId("candidate-fallback-note")).toBeInTheDocument();
    });
    expect(screen.getByTestId("candidate-count")).toHaveTextContent("상의 후보 12개");
    expect(container.querySelectorAll("[data-testid^='candidate-card-']")).toHaveLength(12);
  });

  it("guides selection, generation, publish gating, and library restore in one flow", async () => {
    render(<AdminOutfitsPage />);

    expect(await screen.findByTestId("builder-panel")).toBeInTheDocument();
    expect(screen.getByTestId("generate-results-button")).toBeDisabled();

    fireEvent.click(screen.getByRole("button", { name: "모델 설정 변경" }));
    expect(await screen.findByTestId("model-settings-dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "닫기" }));
    await waitFor(() => {
      expect(screen.queryByTestId("model-settings-dialog")).not.toBeInTheDocument();
    });

    fireEvent.click(screen.getByTestId("candidate-card-top-1"));
    await waitFor(() => {
      expect(screen.getByLabelText("filter-category")).toHaveValue("bottom");
    });

    const bottomRecommendation = await screen.findByTestId("recommendation-card-bottom-1");
    fireEvent.click(within(bottomRecommendation).getByRole("button", { name: "적용" }));

    await waitFor(() => {
      expect(mockApi.composePreview).toHaveBeenCalledWith(
        expect.objectContaining({
          topItemId: "top-1",
          bottomItemId: "bottom-1",
        }),
      );
    });
    expect(await screen.findByTestId("compose-preview-image")).toBeInTheDocument();
    expect(screen.getByTestId("preview-panel")).toHaveAttribute("data-preview-mode", "ready");
    expect(screen.getByTestId("generate-results-button")).toBeEnabled();

    fireEvent.click(screen.getByRole("button", { name: "프롬프트 수정" }));
    expect(await screen.findByTestId("prompt-panel")).toBeInTheDocument();
    expect((screen.getByLabelText("prompt-textarea") as HTMLTextAreaElement).value).toContain("Utility Shirt 1");

    fireEvent.click(screen.getByTestId("generate-results-button"));
    await waitFor(() => {
      expect(mockApi.generateOutfitResults).toHaveBeenCalledWith(
        expect.objectContaining({
          topItemId: "top-1",
          bottomItemId: "bottom-1",
          variantCount: 4,
        }),
      );
    });

    expect(await screen.findByTestId("generated-stage")).toBeInTheDocument();
    expect(screen.getByTestId("generated-results-panel")).toBeInTheDocument();
    expect(screen.getByTestId("preview-panel")).toHaveAttribute("data-preview-mode", "generated");
    expect(screen.getByTestId("publish-selected-button")).toBeDisabled();

    const firstGeneratedResult = screen.getByTestId("generated-result-result-1");
    fireEvent.click(within(firstGeneratedResult).getByRole("button", { name: "선택" }));
    await waitFor(() => {
      expect(screen.getByTestId("publish-selected-button")).toBeEnabled();
    });

    fireEvent.click(screen.getByTestId("publish-selected-button"));
    await waitFor(() => {
      expect(mockApi.createOutfit).toHaveBeenCalledWith(
        expect.objectContaining({
          topItemId: "top-1",
          bottomItemId: "bottom-1",
          heroImagePath: "storage/outfits/workbench/generated/composite.png",
          metadata: expect.objectContaining({
            workbenchMode: "ai",
            selectedResultId: "result-1",
            generatedResults: expect.arrayContaining([expect.objectContaining({ id: "result-1", status: "selected" })]),
          }),
        }),
      );
      expect(mockApi.publishOutfit).toHaveBeenCalledWith("outfit-new");
    });

    expect(await screen.findByTestId("library-panel")).toBeInTheDocument();
    expect(screen.getByText("기존 코디")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("reuse-outfit-outfit-1"));
    expect(await screen.findByTestId("builder-panel")).toBeInTheDocument();
    expect(screen.getByLabelText("outfit-title")).toHaveValue("기존 코디");
    expect(screen.getByTestId("slot-top")).toHaveTextContent("Utility Shirt 1");
    expect(screen.getByTestId("slot-bottom")).toHaveTextContent("Straight Trousers");
    expect(screen.getByTestId("generated-result-result-1")).toBeInTheDocument();
  });
});
