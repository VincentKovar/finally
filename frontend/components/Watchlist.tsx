"use client";

import { useEffect, useRef, useState } from "react";
import type { TickerState } from "@/lib/usePriceStream";
import { formatCurrency, formatPercent } from "@/lib/format";
import Sparkline from "./Sparkline";

interface WatchlistProps {
  tickers: string[];
  prices: Record<string, TickerState>;
  selected: string | null;
  onSelect: (ticker: string) => void;
  onRemove: (ticker: string) => void;
  onAdd: (ticker: string) => void;
}

function WatchlistRow({
  ticker,
  state,
  selected,
  onSelect,
  onRemove,
}: {
  ticker: string;
  state: TickerState | undefined;
  selected: boolean;
  onSelect: () => void;
  onRemove: () => void;
}) {
  const [flash, setFlash] = useState<"up" | "down" | null>(null);
  const lastPrice = useRef<number | undefined>(state?.price);

  useEffect(() => {
    if (state === undefined) return;
    if (lastPrice.current !== undefined && state.price !== lastPrice.current) {
      setFlash(state.price > lastPrice.current ? "up" : "down");
      const t = setTimeout(() => setFlash(null), 500);
      lastPrice.current = state.price;
      return () => clearTimeout(t);
    }
    lastPrice.current = state.price;
  }, [state]);

  const changePct =
    state && state.previousPrice
      ? ((state.price - state.previousPrice) / state.previousPrice) * 100
      : 0;
  const positive = changePct >= 0;

  return (
    <tr
      data-testid={`watchlist-row-${ticker}`}
      onClick={onSelect}
      className={`cursor-pointer border-b border-[var(--border)] transition-colors ${
        selected ? "bg-[var(--bg-3)]" : "hover:bg-[var(--bg-2)]"
      } ${flash === "up" ? "flash-up" : flash === "down" ? "flash-down" : ""}`}
    >
      <td className="py-2 pl-3 font-data font-semibold text-[var(--text-0)]">{ticker}</td>
      <td className="py-2 font-data text-right tabular-nums">
        {state ? formatCurrency(state.price) : "—"}
      </td>
      <td
        className={`py-2 font-data text-right tabular-nums ${
          positive ? "text-[var(--up)]" : "text-[var(--down)]"
        }`}
      >
        {state ? formatPercent(changePct) : "—"}
      </td>
      <td className="py-2 pl-2">
        <Sparkline data={state?.history ?? []} positive={positive} />
      </td>
      <td className="py-2 pr-3 text-right">
        <button
          aria-label={`Remove ${ticker} from watchlist`}
          onClick={(e) => {
            e.stopPropagation();
            onRemove();
          }}
          className="text-[var(--text-2)] hover:text-[var(--down)] px-1"
        >
          ×
        </button>
      </td>
    </tr>
  );
}

export default function Watchlist({
  tickers,
  prices,
  selected,
  onSelect,
  onRemove,
  onAdd,
}: WatchlistProps) {
  const [newTicker, setNewTicker] = useState("");

  return (
    <section className="bg-[var(--bg-1)] border border-[var(--border)] rounded-lg flex flex-col overflow-hidden">
      <div className="px-3 py-2 border-b border-[var(--border)] flex items-center justify-between">
        <h2 className="text-xs font-semibold tracking-wide text-[var(--text-1)] uppercase">
          Watchlist
        </h2>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const t = newTicker.trim().toUpperCase();
            if (t) {
              onAdd(t);
              setNewTicker("");
            }
          }}
          className="flex items-center gap-1"
        >
          <input
            aria-label="Add ticker to watchlist"
            value={newTicker}
            onChange={(e) => setNewTicker(e.target.value)}
            placeholder="+ ticker"
            className="w-20 bg-[var(--bg-3)] border border-[var(--border-bright)] rounded px-2 py-0.5 text-xs font-data outline-none focus:border-[var(--accent-blue)]"
          />
        </form>
      </div>
      <div className="overflow-y-auto max-h-[420px]">
        <table className="w-full text-xs">
          <thead className="sticky top-0 bg-[var(--bg-1)] text-[var(--text-2)]">
            <tr className="border-b border-[var(--border)]">
              <th className="text-left font-medium py-1.5 pl-3">Ticker</th>
              <th className="text-right font-medium py-1.5">Price</th>
              <th className="text-right font-medium py-1.5">Chg %</th>
              <th className="py-1.5 pl-2"></th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {tickers.map((ticker) => (
              <WatchlistRow
                key={ticker}
                ticker={ticker}
                state={prices[ticker]}
                selected={selected === ticker}
                onSelect={() => onSelect(ticker)}
                onRemove={() => onRemove(ticker)}
              />
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
