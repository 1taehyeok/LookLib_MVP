import { expect, test } from "@playwright/test";

test("admin and tablet MVP flow", async ({ page }) => {
  await page.goto("/admin");
  await page.getByTestId("admin-login-button").click();
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();

  await page.goto("/admin/outfits");
  await page.getByTestId("create-outfit-button").click();

  await page.goto("/tablet");
  await expect(page.getByText("LookLib Tablet")).toBeVisible();
  const moodButton = page.getByTestId(/mood-filter-/).first();
  if (await moodButton.isVisible()) {
    await moodButton.click();
  }

  await page.getByTestId(/outfit-card-/).first().click();
  await expect(page.getByTestId("outfit-detail-image")).toBeVisible();
  await page.getByTestId("location-cta-button").click();
  await expect(page.getByTestId("location-result")).toBeVisible();

  await page.goto("/admin/insights");
  await expect(page.getByTestId("attribution-count")).toBeVisible();
});
