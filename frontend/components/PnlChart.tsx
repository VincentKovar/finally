"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { PortfolioSnapshot } from "@/lib/types";
import { formatCurrency } from "@/lib/format";

interface PnlChartProps {
  snapshots: PortfolioSnapshot[];
}

/** Total portfolio value over time, from GET /api/portfolio/history
 * (portfolio_snapshots table, PLAN §7/§10). */
export default function PnlChart({ snapshots }: PnlChartProps) {
  const data = snapshots.map((s) => ({
    t: new Date(s.recorded_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    value: s.total_value,
  }));

  return (
    <section className="bg-[var(--bg-1)] border border-[var(--border)] rounded-lg flex flex-col overflow-hidden">
      <div className="px-3 py-2 border-b border-[var(--border)]">
        <h2 className="text-xs font-semibold tracking-wide text-[var(--text-1)] uppercase">
          Portfolio Value
        </h2>
      </div>
      <div className="p-2 h-40">
        {data.length < 2 ? (
          <div className="w-full h-full flex items-center justify-center text-[var(--text-2)] text-sm">
            Not enough history yet
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: "var(--text-2)" }} axisLine={false} tickLine={false} />
              <YAxis domain={["auto", "auto"]} hide />
              <Tooltip
                contentStyle={{
                  background: "var(--bg-2)",
                  border: "1px solid var(--border-bright)",
                  borderRadius: 6,
                  fontSize: 12,
                }}
                formatter={(value) => [formatCurrency(Number(value)), "Value"]}
              />
              <Line
                type="monotone"
                dataKey="value"
                stroke="var(--accent-yellow)"
                strokeWidth={1.5}
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
