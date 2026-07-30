import { test, expect } from "@playwright/test";

test.describe("AI chat (LLM_MOCK=true)", () => {
  test("send a message, receive a response, trade execution shown inline", async ({ page }) => {
    await page.goto("/");
    // Wait for client-side hydration to finish before interacting —
    // otherwise an early click can land before React attaches handlers.
    await expect(page.getByTestId("watchlist-row-AAPL")).toBeVisible();

    const input = page.getByLabel("Chat message");
    await input.click();
    await input.fill("Analyze my portfolio");
    await expect(input).toHaveValue("Analyze my portfolio");
    await page.getByRole("button", { name: "Send" }).click();

    await expect(page.getByTestId("chat-message-user")).toContainText("Analyze my portfolio");
    await expect(page.getByTestId("chat-message-assistant")).toBeVisible({ timeout: 10_000 });
    await expect(page.getByTestId("chat-message-assistant")).toContainText("mock");

    // The mock response buys 1 AAPL and adds PYPL to the watchlist —
    // verify the inline confirmation and resulting state.
    await expect(page.getByText(/Bought 1 AAPL/)).toBeVisible();
    await expect(page.getByTestId("watchlist-row-PYPL")).toBeVisible();
  });
});
