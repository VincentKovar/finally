"use client";

import { Line, LineChart, ResponsiveContainer, YAxis } from "recharts";

interface SparklineProps {
  data: number[];
  positive: boolean;
}

/** Minimal per-row mini-chart, fed purely from client-accumulated SSE history
 * (PLAN §2/§10 — no historical fetch). Renders nothing meaningful until a
 * couple of ticks have arrived. */
export default function Sparkline({ data, positive }: SparklineProps) {
  if (data.length < 2) {
    return <div className="w-20 h-8 text-[10px] text-[var(--text-2)] flex items-center">warming up…</div>;
  }

  const chartData = data.map((value, i) => ({ i, value }));
  const color = positive ? "var(--up)" : "var(--down)";

  return (
    <div className="w-20 h-8" data-testid="sparkline">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData}>
          <YAxis domain={["dataMin", "dataMax"]} hide />
          <Line
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={1.5}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
