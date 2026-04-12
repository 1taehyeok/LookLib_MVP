import { expect, test, type Page } from "@playwright/test";

const SELECTORS = {
  loginButton: "[data-testid='admin-login-button']",
  titleInput: "input[aria-label='outfit-title']",
  generateButton: "[data-testid='generate-results-button']",
  publishButton: "[data-testid='publish-selected-button']",
  builderTab: "[data-testid='builder-tab']",
  libraryTab: "[data-testid='library-tab']",
  candidateGrid: "[data-testid='candidate-grid']",
  previewPanel: "[data-testid='preview-panel']",
  composePreview: "[data-testid='compose-preview-image']",
  generatedResultsPanel: "[data-testid='generated-results-panel']",
  generatedStage: "[data-testid='generated-stage']",
  detailImage: "[data-testid='outfit-detail-image']",
  locationButton: "[data-testid='location-cta-button']",
  locationResult: "[data-testid='location-result']",
} as const;

test("admin AI workbench publishes a selected result that tablet surfaces use", async ({ page }) => {
  test.slow();

  await page.setViewportSize({ width: 1440, height: 960 });
  await loginAsAdmin(page);

  await page.goto("/admin/outfits");
  await expect(page.locator("[data-testid='builder-panel']")).toBeVisible();
  await expect(page.locator(SELECTORS.builderTab)).toHaveAttribute("aria-selected", "true");
  await expect(page.locator(SELECTORS.candidateGrid)).toBeVisible();
  await expect(page.locator(SELECTORS.previewPanel)).toBeVisible();
  await expect(page.locator("[data-testid='candidate-count']")).not.toContainText("0개");
  await expect(page.locator(SELECTORS.previewPanel)).toHaveAttribute("data-preview-mode", "compact");

  const visibleCandidates = await page.locator("[data-testid^='candidate-card-']").count();
  expect(visibleCandidates).toBeGreaterThanOrEqual(12);
  const firstCandidateBox = await page.locator("[data-testid^='candidate-card-']").first().boundingBox();
  expect(firstCandidateBox).not.toBeNull();
  expect(firstCandidateBox!.y).toBeLessThan(900);

  const title = `E2E AI Workbench ${Date.now()}`;
  await page.locator(SELECTORS.titleInput).fill(title);

  await clickFirstCandidate(page);
  await expect(page.getByRole("combobox", { name: "filter-category" })).toHaveValue("bottom");
  await clickFirstCandidate(page);
  await expect(page.locator(SELECTORS.composePreview)).toBeVisible();
  await expect(page.locator(SELECTORS.previewPanel)).toHaveAttribute("data-preview-mode", "ready");

  await page.locator(SELECTORS.generateButton).click();
  await expect(page.locator(SELECTORS.generatedStage)).toBeVisible();
  await expect(page.locator(SELECTORS.generatedResultsPanel)).toBeVisible();
  await expect(page.locator(SELECTORS.previewPanel)).toHaveAttribute("data-preview-mode", "generated");

  const firstGeneratedCard = page.locator("[data-testid^='generated-result-']").first();
  await firstGeneratedCard.getByRole("button", { name: "선택" }).click();
  await expect(page.locator(SELECTORS.publishButton)).toBeEnabled();

  const createResponsePromise = page.waitForResponse((response) => {
    return response.url().endsWith("/admin/outfits") && response.request().method() === "POST" && response.ok();
  });
  const publishResponsePromise = page.waitForResponse((response) => {
    return response.url().includes("/admin/outfits/") && response.url().includes("/publish") && response.request().method() === "POST" && response.ok();
  });

  await page.locator(SELECTORS.publishButton).click();

  const createdOutfit = (await (await createResponsePromise).json()) as { id: string; title: string };
  expect(createdOutfit.id).toBeTruthy();
  expect(createdOutfit.title).toBe(title);
  await publishResponsePromise;

  await expect(page.locator("[data-testid='library-panel']")).toBeVisible();
  await expect(page.locator(SELECTORS.libraryTab)).toHaveAttribute("aria-selected", "true");

  await page.goto("/tablet");
  await expect(page.getByText("LookLib Tablet")).toBeVisible();

  const tabletCard = page.getByTestId(`outfit-card-${createdOutfit.id}`);
  await expect(tabletCard).toBeVisible();
  const tabletArticle = page.locator("article").filter({ has: tabletCard }).first();
  await expect(tabletArticle.locator("img").first()).toHaveAttribute("src", /\/generated\//);

  await tabletCard.click();
  await expect(page).toHaveURL(new RegExp(`/tablet/outfits/${createdOutfit.id}$`));
  await expect(page.locator(SELECTORS.detailImage)).toHaveAttribute("src", /\/generated\//);

  await page.locator(SELECTORS.locationButton).click();
  await expect(page.locator(SELECTORS.locationResult)).toBeVisible();
});

async function loginAsAdmin(page: Page) {
  await gotoWithRetry(page, "/admin");
  await page.locator(SELECTORS.loginButton).click();
  await expect(page.locator(SELECTORS.loginButton)).toHaveCount(0);
}

async function clickFirstCandidate(page: Page) {
  const cards = page.locator("[data-testid^='candidate-card-']");
  await expect(cards.first()).toBeVisible();
  await cards.first().click();
}

async function gotoWithRetry(page: Page, path: string, attempts = 4) {
  let lastError: unknown = null;
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    try {
      await page.goto(path, { waitUntil: "domcontentloaded", timeout: 120_000 });
      return;
    } catch (error) {
      lastError = error;
      await page.waitForTimeout(1_500 * (attempt + 1));
    }
  }
  throw lastError;
}
