"use client";

import { useEffect, useRef, useState } from "react";
import type { ChatMessage } from "@/lib/types";

interface ChatPanelProps {
  messages: ChatMessage[];
  loading: boolean;
  onSend: (message: string) => void;
}

/** Collapsible AI chat sidebar (PLAN §10). Trade/watchlist actions the AI
 * executed are rendered inline as confirmations under the assistant's
 * message, per PLAN §9. */
export default function ChatPanel({ messages, loading, onSend }: ChatPanelProps) {
  const [open, setOpen] = useState(true);
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = scrollRef.current;
    if (el && typeof el.scrollTo === "function") {
      el.scrollTo({ top: el.scrollHeight });
    }
  }, [messages, loading]);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text) return;
    onSend(text);
    setInput("");
  };

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        aria-label="Open AI chat"
        className="w-8 bg-[var(--bg-1)] border border-[var(--border)] rounded-lg flex items-center justify-center text-[var(--text-1)]"
      >
        AI
      </button>
    );
  }

  return (
    <section className="w-80 bg-[var(--bg-1)] border border-[var(--border)] rounded-lg flex flex-col overflow-hidden">
      <div className="px-3 py-2 border-b border-[var(--border)] flex items-center justify-between">
        <h2 className="text-xs font-semibold tracking-wide text-[var(--text-1)] uppercase">
          AI Copilot
        </h2>
        <button
          onClick={() => setOpen(false)}
          aria-label="Collapse AI chat"
          className="text-[var(--text-2)] hover:text-[var(--text-0)]"
        >
          ×
        </button>
      </div>
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-3 py-2 space-y-3 text-sm">
        {messages.length === 0 && (
          <p className="text-[var(--text-2)] text-xs">
            Ask FinAlly about your portfolio, or tell it to make a trade.
          </p>
        )}
        {messages.map((m) => (
          <div key={m.id} data-testid={`chat-message-${m.role}`}>
            <div
              className={`rounded-lg px-3 py-2 ${
                m.role === "user"
                  ? "bg-[var(--bg-3)] ml-6"
                  : "bg-[var(--bg-2)] border border-[var(--border)] mr-6"
              }`}
            >
              {m.content}
            </div>
            {m.actions?.trades && m.actions.trades.length > 0 && (
              <div className="mt-1 mr-6 text-xs space-y-1">
                {m.actions.trades.map((t, i) => (
                  <div
                    key={i}
                    className="px-2 py-1 rounded border border-[var(--border)] text-[var(--text-1)] font-data"
                  >
                    {t.side === "buy" ? "Bought" : "Sold"} {t.quantity} {t.ticker}
                  </div>
                ))}
              </div>
            )}
            {m.actions?.watchlist_changes && m.actions.watchlist_changes.length > 0 && (
              <div className="mt-1 mr-6 text-xs space-y-1">
                {m.actions.watchlist_changes.map((w, i) => (
                  <div
                    key={i}
                    className="px-2 py-1 rounded border border-[var(--border)] text-[var(--text-1)] font-data"
                  >
                    {w.action === "add" ? "Added" : "Removed"} {w.ticker} {w.action === "add" ? "to" : "from"} watchlist
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div
            data-testid="chat-loading"
            className="mr-6 bg-[var(--bg-2)] border border-[var(--border)] rounded-lg px-3 py-2 text-[var(--text-2)] text-xs"
          >
            FinAlly is thinking…
          </div>
        )}
      </div>
      <form onSubmit={submit} className="p-2 border-t border-[var(--border)] flex gap-1">
        <input
          aria-label="Chat message"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask FinAlly…"
          className="flex-1 bg-[var(--bg-3)] border border-[var(--border-bright)] rounded px-2 py-1.5 text-sm outline-none focus:border-[var(--accent-blue)]"
        />
        <button
          type="submit"
          className="px-3 py-1.5 rounded text-sm font-semibold text-white"
          style={{ backgroundColor: "var(--accent-purple)" }}
        >
          Send
        </button>
      </form>
    </section>
  );
}
