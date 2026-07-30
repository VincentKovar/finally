import { render, screen, fireEvent } from "@testing-library/react";
import Watchlist from "@/components/Watchlist";
import type { TickerState } from "@/lib/usePriceStream";

function makeState(price: number, previousPrice: number): TickerState {
  return {
    ticker: "AAPL",
    price,
    previousPrice,
    direction: price >= previousPrice ? "up" : "down",
    history: [previousPrice, price],
    lastUpdated: new Date().toISOString(),
  };
}

describe("Watchlist", () => {
  it("renders every ticker as a row", () => {
    render(
      <Watchlist
        tickers={["AAPL", "GOOGL"]}
        prices={{}}
        selected={null}
        onSelect={jest.fn()}
        onRemove={jest.fn()}
        onAdd={jest.fn()}
      />
    );
    expect(screen.getByTestId("watchlist-row-AAPL")).toBeInTheDocument();
    expect(screen.getByTestId("watchlist-row-GOOGL")).toBeInTheDocument();
  });

  it("applies a flash-up class when a ticker's price increases", () => {
    const { rerender } = render(
      <Watchlist
        tickers={["AAPL"]}
        prices={{ AAPL: makeState(190, 190) }}
        selected={null}
        onSelect={jest.fn()}
        onRemove={jest.fn()}
        onAdd={jest.fn()}
      />
    );

    rerender(
      <Watchlist
        tickers={["AAPL"]}
        prices={{ AAPL: makeState(192, 190) }}
        selected={null}
        onSelect={jest.fn()}
        onRemove={jest.fn()}
        onAdd={jest.fn()}
      />
    );

    expect(screen.getByTestId("watchlist-row-AAPL")).toHaveClass("flash-up");
  });

  it("applies a flash-down class when a ticker's price decreases", () => {
    const { rerender } = render(
      <Watchlist
        tickers={["AAPL"]}
        prices={{ AAPL: makeState(190, 190) }}
        selected={null}
        onSelect={jest.fn()}
        onRemove={jest.fn()}
        onAdd={jest.fn()}
      />
    );

    rerender(
      <Watchlist
        tickers={["AAPL"]}
        prices={{ AAPL: makeState(185, 190) }}
        selected={null}
        onSelect={jest.fn()}
        onRemove={jest.fn()}
        onAdd={jest.fn()}
      />
    );

    expect(screen.getByTestId("watchlist-row-AAPL")).toHaveClass("flash-down");
  });

  it("calls onAdd with the uppercased ticker when the add form is submitted", () => {
    const onAdd = jest.fn();
    render(
      <Watchlist
        tickers={[]}
        prices={{}}
        selected={null}
        onSelect={jest.fn()}
        onRemove={jest.fn()}
        onAdd={onAdd}
      />
    );

    const input = screen.getByLabelText("Add ticker to watchlist");
    fireEvent.change(input, { target: { value: "pypl" } });
    fireEvent.submit(input.closest("form")!);

    expect(onAdd).toHaveBeenCalledWith("PYPL");
  });

  it("calls onRemove when a row's remove button is clicked", () => {
    const onRemove = jest.fn();
    render(
      <Watchlist
        tickers={["AAPL"]}
        prices={{}}
        selected={null}
        onSelect={jest.fn()}
        onRemove={onRemove}
        onAdd={jest.fn()}
      />
    );

    fireEvent.click(screen.getByLabelText("Remove AAPL from watchlist"));
    expect(onRemove).toHaveBeenCalledWith("AAPL");
  });

  it("calls onSelect when a row is clicked", () => {
    const onSelect = jest.fn();
    render(
      <Watchlist
        tickers={["AAPL"]}
        prices={{}}
        selected={null}
        onSelect={onSelect}
        onRemove={jest.fn()}
        onAdd={jest.fn()}
      />
    );

    fireEvent.click(screen.getByTestId("watchlist-row-AAPL"));
    expect(onSelect).toHaveBeenCalledWith("AAPL");
  });
});
