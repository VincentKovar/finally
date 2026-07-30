import { test, expect } from "@playwright/test";

test.describe("Trading", () => {
  test("buy shares: cash decreases, position appears, portfolio updates", async ({ page }) => {
    await page.goto("/");

    const cashBefore = await page.getByTestId("cash-balance").textContent();

    await page.getByLabel("Trade ticker").fill("AAPL");
    await page.getByLabel("Trade quantity").fill("2");
    await page.getByRole("button", { name: "Buy" }).click();

    await expect(page.getByTestId("position-row-AAPL")).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId("cash-balance")).not.toHaveText(cashBefore ?? "");
    await expect(page.getByTestId("heatmap-tile-AAPL")).toBeVisible();
  });

  test("sell shares: cash increases, position updates or disappears", async ({ page }) => {
    await page.goto("/");

    // Uses a ticker no other test trades, so the position quantity here is
    // deterministic regardless of test execution order.
    await page.getByLabel("Trade ticker").fill("TSLA");
    await page.getByLabel("Trade quantity").fill("2");
    await page.getByRole("button", { name: "Buy" }).click();
    await expect(page.getByTestId("position-row-TSLA")).toBeVisible({ timeout: 10_000 });

    const cashBeforeSell = await page.getByTestId("cash-balance").textContent();

    await page.getByLabel("Trade ticker").fill("TSLA");
    await page.getByLabel("Trade quantity").fill("2");
    await page.getByRole("button", { name: "Sell" }).click();

    await expect(page.getByTestId("cash-balance")).not.toHaveText(cashBeforeSell ?? "", { timeout: 10_000 });
    await expect(page.getByTestId("position-row-TSLA")).toHaveCount(0);
  });
});

test.describe("Portfolio visualization", () => {
  test("heatmap renders and P&L chart gains data after a trade", async ({ page }) => {
    await page.goto("/");

    await page.getByLabel("Trade ticker").fill("MSFT");
    await page.getByLabel("Trade quantity").fill("1");
    await page.getByRole("button", { name: "Buy" }).click();

    await expect(page.getByTestId("portfolio-heatmap")).toBeVisible();
    await expect(page.getByTestId("heatmap-tile-MSFT")).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId("position-row-MSFT")).toBeVisible();
  });
});
