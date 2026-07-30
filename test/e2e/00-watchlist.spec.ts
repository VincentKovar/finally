import { test, expect } from "@playwright/test";

test.describe("Fresh start", () => {
  test("shows default watchlist, $10k cash, and streaming prices", async ({ page }) => {
    await page.goto("/");

    // Default 10-ticker watchlist (PLAN §7 seed data).
    const tickers = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"];
    for (const t of tickers) {
      await expect(page.getByTestId(`watchlist-row-${t}`)).toBeVisible();
    }

    await expect(page.getByTestId("cash-balance")).toContainText("10,000");
    await expect(page.getByTestId("connection-status")).toBeVisible();

    // Prices stream in over SSE — wait for a non-placeholder price to appear.
    await expect(page.getByTestId("watchlist-row-AAPL")).not.toContainText("—", { timeout: 10_000 });
  });
});

test.describe("Watchlist management", () => {
  test("add and remove a ticker", async ({ page }) => {
    await page.goto("/");

    await page.getByLabel("Add ticker to watchlist").fill("PYPL");
    await page.getByLabel("Add ticker to watchlist").press("Enter");

    await expect(page.getByTestId("watchlist-row-PYPL")).toBeVisible();

    await page.getByLabel("Remove PYPL from watchlist").click();
    await expect(page.getByTestId("watchlist-row-PYPL")).toHaveCount(0);
  });
});
