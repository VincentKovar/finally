"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { usePriceStream } from "@/lib/usePriceStream";
import type { ChatMessage, Portfolio, PortfolioSnapshot, TradeSide, WatchlistItem } from "@/lib/types";
import Header from "./Header";
import Watchlist from "./Watchlist";
import MainChart from "./MainChart";
import PortfolioHeatmap from "./PortfolioHeatmap";
import PnlChart from "./PnlChart";
import PositionsTable from "./PositionsTable";
import TradeBar from "./TradeBar";
import ChatPanel from "./ChatPanel";

/** `crypto.randomUUID()` only exists in secure contexts (https, or the
 * literal hostname "localhost") — it throws when the app is reached over
 * plain http via any other hostname/IP (e.g. a container's service name or
 * a LAN address), which crashes the chat send handler. Fall back to a
 * non-cryptographic id in that case; these ids are only used as React
 * list keys / local message identity, never for anything security-sensitive. */
function generateId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    try {
      return crypto.randomUUID();
    } catch {
      // fall through to the non-secure-context fallback below
    }
  }
  return `id-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

const DEFAULT_WATCHLIST = [
  "AAPL",
  "GOOGL",
  "MSFT",
  "AMZN",
  "TSLA",
  "NVDA",
  "META",
  "JPM",
  "V",
  "NFLX",
];

const EMPTY_PORTFOLIO: Portfolio = {
  cash_balance: 10000,
  positions: [],
  total_value: 10000,
  total_unrealized_pnl: 0,
};

/**
 * Top-level client component wiring together the terminal UI. Owns:
 * - the SSE price stream (watchlist prices + selected-ticker sparkline history)
 * - portfolio / watchlist / chat state, fetched from the backend API
 *
 * The backend isn't live yet in this environment; every fetch here fails
 * closed to sensible defaults (empty portfolio, the documented default
 * watchlist) rather than throwing, so the static export still renders and
 * is usable to develop against once the backend comes online.
 */
export default function TerminalApp() {
  const { prices, status } = usePriceStream();
  const [watchlist, setWatchlist] = useState<string[]>(DEFAULT_WATCHLIST);
  const [selected, setSelected] = useState<string | null>(DEFAULT_WATCHLIST[0]);
  const [portfolio, setPortfolio] = useState<Portfolio>(EMPTY_PORTFOLIO);
  const [snapshots, setSnapshots] = useState<PortfolioSnapshot[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chatLoading, setChatLoading] = useState(false);

  useEffect(() => {
    api
      .getWatchlist()
      .then((items: WatchlistItem[]) => {
        if (items.length > 0) setWatchlist(items.map((i) => i.ticker));
      })
      .catch(() => {
        // Backend not reachable yet — keep the documented default watchlist.
      });

    api
      .getPortfolio()
      .then(setPortfolio)
      .catch(() => {
        // Backend not reachable yet — keep the default $10k cash / no positions.
      });

    api
      .getPortfolioHistory()
      .then(setSnapshots)
      .catch(() => {
        // No history yet.
      });
  }, []);

  const refreshPortfolio = () => {
    api.getPortfolio().then(setPortfolio).catch(() => {});
    api.getPortfolioHistory().then(setSnapshots).catch(() => {});
  };

  const refreshWatchlist = () => {
    api
      .getWatchlist()
      .then((items: WatchlistItem[]) => setWatchlist(items.map((i) => i.ticker)))
      .catch(() => {});
  };

  const handleAdd = (ticker: string) => {
    if (watchlist.includes(ticker)) return;
    setWatchlist((prev) => [...prev, ticker]);
    api.addToWatchlist(ticker).catch(() => {
      // Optimistic add stays even if the backend call fails/isn't live.
    });
  };

  const handleRemove = (ticker: string) => {
    setWatchlist((prev) => prev.filter((t) => t !== ticker));
    if (selected === ticker) setSelected(null);
    api.removeFromWatchlist(ticker).catch(() => {});
  };

  const handleTrade = (ticker: string, quantity: number, side: TradeSide) => {
    api
      .trade({ ticker, quantity, side })
      .then(() => {
        // POST /api/portfolio/trade returns the executed trade record, not
        // a full Portfolio — refetch to get the authoritative positions/cash.
        refreshPortfolio();
      })
      .catch(() => {
        // Trade couldn't be submitted (backend not live, or validation
        // failure) — no optimistic mutation of cash/positions since we
        // can't validate sufficient cash/shares client-side reliably.
      });
  };

  const handleSend = (text: string) => {
    const userMsg: ChatMessage = {
      id: generateId(),
      role: "user",
      content: text,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setChatLoading(true);

    api
      .sendChatMessage(text)
      .then((res) => {
        const assistantMsg: ChatMessage = {
          id: generateId(),
          role: "assistant",
          content: res.message,
          actions: { trades: res.trades, watchlist_changes: res.watchlist_changes },
          created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, assistantMsg]);
        if (res.trades?.length) {
          refreshPortfolio();
        }
        if (res.watchlist_changes?.length) {
          refreshWatchlist();
        }
      })
      .catch(() => {
        const errorMsg: ChatMessage = {
          id: generateId(),
          role: "assistant",
          content: "FinAlly is unavailable right now — the backend isn't reachable.",
          created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, errorMsg]);
      })
      .finally(() => setChatLoading(false));
  };

  const selectedHistory = selected ? prices[selected]?.history ?? [] : [];

  return (
    <div className="flex flex-col flex-1 min-h-screen">
      <Header
        totalValue={portfolio.total_value}
        cashBalance={portfolio.cash_balance}
        status={status}
      />
      <main className="flex-1 flex gap-3 p-3 overflow-hidden">
        <div className="flex flex-col gap-3 w-80 shrink-0">
          <Watchlist
            tickers={watchlist}
            prices={prices}
            selected={selected}
            onSelect={setSelected}
            onRemove={handleRemove}
            onAdd={handleAdd}
          />
          <PortfolioHeatmap positions={portfolio.positions} />
        </div>

        <div className="flex flex-col gap-3 flex-1 min-w-0">
          <MainChart ticker={selected} history={selectedHistory} />
          <div className="grid grid-cols-2 gap-3">
            <PnlChart snapshots={snapshots} />
            <PositionsTable positions={portfolio.positions} />
          </div>
          <TradeBar defaultTicker={selected ?? undefined} onTrade={handleTrade} />
        </div>

        <ChatPanel messages={messages} loading={chatLoading} onSend={handleSend} />
      </main>
    </div>
  );
}
