import { render, screen, fireEvent } from "@testing-library/react";
import ChatPanel from "@/components/ChatPanel";
import type { ChatMessage } from "@/lib/types";

describe("ChatPanel", () => {
  it("renders user and assistant messages", () => {
    const messages: ChatMessage[] = [
      { id: "1", role: "user", content: "How's my portfolio?", created_at: "" },
      { id: "2", role: "assistant", content: "You're up 3% today.", created_at: "" },
    ];
    render(<ChatPanel messages={messages} loading={false} onSend={jest.fn()} />);

    expect(screen.getByText("How's my portfolio?")).toBeInTheDocument();
    expect(screen.getByText("You're up 3% today.")).toBeInTheDocument();
  });

  it("shows a loading indicator while waiting for a response", () => {
    render(<ChatPanel messages={[]} loading={true} onSend={jest.fn()} />);
    expect(screen.getByTestId("chat-loading")).toBeInTheDocument();
  });

  it("does not show a loading indicator when not loading", () => {
    render(<ChatPanel messages={[]} loading={false} onSend={jest.fn()} />);
    expect(screen.queryByTestId("chat-loading")).not.toBeInTheDocument();
  });

  it("renders inline trade and watchlist confirmations for assistant actions", () => {
    const messages: ChatMessage[] = [
      {
        id: "1",
        role: "assistant",
        content: "Bought some AAPL for you.",
        actions: {
          trades: [{ ticker: "AAPL", side: "buy", quantity: 10 }],
          watchlist_changes: [{ ticker: "PYPL", action: "add" }],
        },
        created_at: "",
      },
    ];
    render(<ChatPanel messages={messages} loading={false} onSend={jest.fn()} />);

    expect(screen.getByText(/Bought 10 AAPL/)).toBeInTheDocument();
    expect(screen.getByText(/Added PYPL to watchlist/)).toBeInTheDocument();
  });

  it("calls onSend with the typed message and clears the input", () => {
    const onSend = jest.fn();
    render(<ChatPanel messages={[]} loading={false} onSend={onSend} />);

    const input = screen.getByLabelText("Chat message") as HTMLInputElement;
    fireEvent.change(input, { target: { value: "Buy 5 TSLA" } });
    fireEvent.submit(input.closest("form")!);

    expect(onSend).toHaveBeenCalledWith("Buy 5 TSLA");
    expect(input.value).toBe("");
  });
});
