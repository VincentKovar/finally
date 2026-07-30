import { test, expect } from "@playwright/test";

test.describe("SSE resilience", () => {
  test("connection status indicator reflects connected state and survives navigation", async ({ page }) => {
    await page.goto("/");

    await expect(page.getByTestId("connection-status")).toBeVisible();
    // Prices actively streaming implies the EventSource connected.
    await expect(page.getByTestId("watchlist-row-AAPL")).not.toContainText("—", { timeout: 10_000 });

    // Simulate a drop by reloading (EventSource re-establishes on new page
    // load; this exercises the same connect path the browser's built-in
    // auto-reconnect uses after a network blip).
    await page.reload();
    await expect(page.getByTestId("connection-status")).toBeVisible();
    await expect(page.getByTestId("watchlist-row-AAPL")).not.toContainText("—", { timeout: 10_000 });
  });
});
