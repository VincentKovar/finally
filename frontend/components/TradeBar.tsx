"use client";

import { useState } from "react";
import type { TradeSide } from "@/lib/types";

interface TradeBarProps {
  defaultTicker?: string;
  onTrade: (ticker: string, quantity: number, side: TradeSide) => void;
}

/** Market orders only, instant fill, no confirmation dialog (PLAN §2/§10). */
export default function TradeBar({ defaultTicker, onTrade }: TradeBarProps) {
  const [ticker, setTicker] = useState(defaultTicker ?? "");
  const [quantity, setQuantity] = useState("");

  const submit = (side: TradeSide) => {
    const t = ticker.trim().toUpperCase();
    const q = parseFloat(quantity);
    if (!t || !Number.isFinite(q) || q <= 0) return;
    onTrade(t, q, side);
    setQuantity("");
  };

  return (
    <section className="bg-[var(--bg-1)] border border-[var(--border)] rounded-lg px-3 py-2 flex items-center gap-2">
      <h2 className="text-xs font-semibold tracking-wide text-[var(--text-1)] uppercase mr-2">
        Trade
      </h2>
      <input
        aria-label="Trade ticker"
        value={ticker}
        onChange={(e) => setTicker(e.target.value)}
        placeholder="TICKER"
        className="w-24 bg-[var(--bg-3)] border border-[var(--border-bright)] rounded px-2 py-1 text-sm font-data outline-none focus:border-[var(--accent-blue)]"
      />
      <input
        aria-label="Trade quantity"
        value={quantity}
        onChange={(e) => setQuantity(e.target.value)}
        placeholder="Qty"
        type="number"
        min="0"
        step="any"
        className="w-24 bg-[var(--bg-3)] border border-[var(--border-bright)] rounded px-2 py-1 text-sm font-data outline-none focus:border-[var(--accent-blue)]"
      />
      <button
        onClick={() => submit("buy")}
        className="px-4 py-1 rounded text-sm font-semibold text-white"
        style={{ backgroundColor: "var(--accent-purple)" }}
      >
        Buy
      </button>
      <button
        onClick={() => submit("sell")}
        className="px-4 py-1 rounded text-sm font-semibold border"
        style={{ borderColor: "var(--down)", color: "var(--down)" }}
      >
        Sell
      </button>
    </section>
  );
}
