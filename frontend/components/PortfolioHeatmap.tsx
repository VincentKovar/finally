"use client";

import type { Position } from "@/lib/types";
import { formatPercent } from "@/lib/format";

interface PortfolioHeatmapProps {
  positions: Position[];
}

/** Treemap-style heatmap: each tile is a position, sized by portfolio
 * weight, colored by P&L (PLAN §10). Implemented with a CSS grid rather
 * than Recharts' Treemap component for full control over the color ramp
 * and label legibility at small tile sizes. */
export default function PortfolioHeatmap({ positions }: PortfolioHeatmapProps) {
  const totalValue = positions.reduce((sum, p) => sum + p.quantity * p.current_price, 0);

  return (
    <section
      data-testid="portfolio-heatmap"
      className="bg-[var(--bg-1)] border border-[var(--border)] rounded-lg flex flex-col overflow-hidden"
    >
      <div className="px-3 py-2 border-b border-[var(--border)]">
        <h2 className="text-xs font-semibold tracking-wide text-[var(--text-1)] uppercase">
          Portfolio Heatmap
        </h2>
      </div>
      <div className="p-2 flex-1">
        {positions.length === 0 ? (
          <div className="h-24 flex items-center justify-center text-[var(--text-2)] text-sm">
            No open positions
          </div>
        ) : (
          <div className="flex flex-wrap gap-1 h-full">
            {positions.map((p) => {
              const weight = totalValue > 0 ? (p.quantity * p.current_price) / totalValue : 0;
              const basis = Math.max(weight * 100, 12);
              const intensity = Math.min(Math.abs(p.pnl_percent) / 10, 1);
              const bg =
                p.pnl_percent >= 0
                  ? `rgba(47, 191, 113, ${0.15 + intensity * 0.55})`
                  : `rgba(229, 72, 77, ${0.15 + intensity * 0.55})`;
              return (
                <div
                  key={p.ticker}
                  data-testid={`heatmap-tile-${p.ticker}`}
                  style={{ backgroundColor: bg, flexBasis: `${basis}%` }}
                  className="min-w-[80px] h-20 rounded flex flex-col items-center justify-center border border-[var(--border)]"
                >
                  <span className="font-data font-semibold text-sm text-[var(--text-0)]">
                    {p.ticker}
                  </span>
                  <span
                    className={`font-data text-xs ${
                      p.pnl_percent >= 0 ? "text-[var(--up)]" : "text-[var(--down)]"
                    }`}
                  >
                    {formatPercent(p.pnl_percent)}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}
