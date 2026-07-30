"use client";

import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatCurrency } from "@/lib/format";

interface MainChartProps {
  ticker: string | null;
  history: number[];
}

/** Larger chart for the selected ticker (PLAN §10). Built on Recharts —
 * see the top-level README/report note on why Recharts was chosen over
 * Lightweight Charts for this project. */
export default function MainChart({ ticker, history }: MainChartProps) {
  const data = history.map((value, i) => ({ i, value }));

  return (
    <section className="bg-[var(--bg-1)] border border-[var(--border)] rounded-lg flex flex-col overflow-hidden flex-1 min-h-[260px]">
      <div className="px-3 py-2 border-b border-[var(--border)] flex items-center justify-between">
        <h2 className="text-xs font-semibold tracking-wide text-[var(--text-1)] uppercase">
          {ticker ? `${ticker} — Price` : "Select a ticker"}
        </h2>
        {data.length > 0 && (
          <span className="font-data text-sm text-[var(--text-0)]">
            {formatCurrency(data[data.length - 1].value)}
          </span>
        )}
      </div>
      <div className="flex-1 p-2">
        {data.length < 2 ? (
          <div className="w-full h-full flex items-center justify-center text-[var(--text-2)] text-sm">
            {ticker ? "Waiting for price data…" : "Click a ticker in the watchlist"}
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data}>
              <defs>
                <linearGradient id="chartFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="var(--accent-blue)" stopOpacity={0.35} />
                  <stop offset="100%" stopColor="var(--accent-blue)" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="i" hide />
              <YAxis domain={["dataMin", "dataMax"]} hide />
              <Tooltip
                contentStyle={{
                  background: "var(--bg-2)",
                  border: "1px solid var(--border-bright)",
                  borderRadius: 6,
                  fontSize: 12,
                }}
                labelFormatter={() => ""}
                formatter={(value) => [formatCurrency(Number(value)), "Price"]}
              />
              <Area
                type="monotone"
                dataKey="value"
                stroke="var(--accent-blue)"
                strokeWidth={1.5}
                fill="url(#chartFill)"
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
