"use client";

import type { Position } from "@/lib/types";
import { formatCurrency, formatPercent, formatQuantity } from "@/lib/format";

interface PositionsTableProps {
  positions: Position[];
}

export default function PositionsTable({ positions }: PositionsTableProps) {
  return (
    <section className="bg-[var(--bg-1)] border border-[var(--border)] rounded-lg flex flex-col overflow-hidden">
      <div className="px-3 py-2 border-b border-[var(--border)]">
        <h2 className="text-xs font-semibold tracking-wide text-[var(--text-1)] uppercase">
          Positions
        </h2>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead className="text-[var(--text-2)]">
            <tr className="border-b border-[var(--border)]">
              <th className="text-left font-medium py-1.5 pl-3">Ticker</th>
              <th className="text-right font-medium py-1.5">Qty</th>
              <th className="text-right font-medium py-1.5">Avg Cost</th>
              <th className="text-right font-medium py-1.5">Price</th>
              <th className="text-right font-medium py-1.5">P&amp;L</th>
              <th className="text-right font-medium py-1.5 pr-3">% Chg</th>
            </tr>
          </thead>
          <tbody>
            {positions.length === 0 ? (
              <tr>
                <td colSpan={6} className="py-4 text-center text-[var(--text-2)]">
                  No open positions
                </td>
              </tr>
            ) : (
              positions.map((p) => (
                <tr
                  key={p.ticker}
                  data-testid={`position-row-${p.ticker}`}
                  className="border-b border-[var(--border)] last:border-0"
                >
                  <td className="py-1.5 pl-3 font-data font-semibold">{p.ticker}</td>
                  <td className="py-1.5 text-right font-data">{formatQuantity(p.quantity)}</td>
                  <td className="py-1.5 text-right font-data">{formatCurrency(p.avg_cost)}</td>
                  <td className="py-1.5 text-right font-data">{formatCurrency(p.current_price)}</td>
                  <td
                    className={`py-1.5 text-right font-data ${
                      p.unrealized_pnl >= 0 ? "text-[var(--up)]" : "text-[var(--down)]"
                    }`}
                  >
                    {formatCurrency(p.unrealized_pnl)}
                  </td>
                  <td
                    className={`py-1.5 text-right font-data pr-3 ${
                      p.pnl_percent >= 0 ? "text-[var(--up)]" : "text-[var(--down)]"
                    }`}
                  >
                    {formatPercent(p.pnl_percent)}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
