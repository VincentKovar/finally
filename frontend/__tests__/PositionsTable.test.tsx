import { render, screen } from "@testing-library/react";
import PositionsTable from "@/components/PositionsTable";
import type { Position } from "@/lib/types";

describe("PositionsTable", () => {
  it("shows a placeholder row when there are no positions", () => {
    render(<PositionsTable positions={[]} />);
    expect(screen.getByText("No open positions")).toBeInTheDocument();
  });

  it("renders computed P&L and % change for each position", () => {
    const positions: Position[] = [
      {
        ticker: "AAPL",
        quantity: 10,
        avg_cost: 100,
        current_price: 110,
        unrealized_pnl: 100,
        pnl_percent: 10,
      },
      {
        ticker: "TSLA",
        quantity: 5,
        avg_cost: 200,
        current_price: 180,
        unrealized_pnl: -100,
        pnl_percent: -10,
      },
    ];
    render(<PositionsTable positions={positions} />);

    const aaplRow = screen.getByTestId("position-row-AAPL");
    expect(aaplRow).toHaveTextContent("AAPL");
    expect(aaplRow).toHaveTextContent("10");
    expect(aaplRow).toHaveTextContent("+10.00%");

    const tslaRow = screen.getByTestId("position-row-TSLA");
    expect(tslaRow).toHaveTextContent("-10.00%");
  });
});
