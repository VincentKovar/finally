import { render, screen } from "@testing-library/react";
import Header from "@/components/Header";

describe("Header", () => {
  it("shows the live portfolio value and cash balance", () => {
    render(<Header totalValue={12345.67} cashBalance={5000} status="connected" />);
    expect(screen.getByTestId("total-value")).toHaveTextContent("$12,345.67");
    expect(screen.getByTestId("cash-balance")).toHaveTextContent("$5,000.00");
  });

  it.each([
    ["connected", "Live"],
    ["reconnecting", "Reconnecting"],
    ["disconnected", "Disconnected"],
  ] as const)("shows the %s status label", (status, label) => {
    render(<Header totalValue={0} cashBalance={0} status={status} />);
    expect(screen.getByTestId("connection-status")).toHaveTextContent(label);
  });
});
