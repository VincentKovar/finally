"use client";

import type { ConnectionStatus } from "@/lib/types";
import { formatCurrency } from "@/lib/format";

interface HeaderProps {
  totalValue: number;
  cashBalance: number;
  status: ConnectionStatus;
}

const statusColor: Record<ConnectionStatus, string> = {
  connected: "var(--up)",
  reconnecting: "var(--accent-yellow)",
  disconnected: "var(--down)",
};

const statusLabel: Record<ConnectionStatus, string> = {
  connected: "Live",
  reconnecting: "Reconnecting",
  disconnected: "Disconnected",
};

export default function Header({ totalValue, cashBalance, status }: HeaderProps) {
  return (
    <header className="flex items-center justify-between px-4 py-2 border-b border-[var(--border)] bg-[var(--bg-1)]">
      <div className="flex items-center gap-2">
        <span className="font-semibold tracking-tight text-[var(--text-0)]">
          Fin<span style={{ color: "var(--accent-yellow)" }}>Ally</span>
        </span>
        <span
          className="flex items-center gap-1.5 text-xs text-[var(--text-1)] ml-4"
          data-testid="connection-status"
        >
          <span
            className="status-dot"
            style={{ backgroundColor: statusColor[status], color: statusColor[status] }}
          />
          {statusLabel[status]}
        </span>
      </div>
      <div className="flex items-center gap-6 font-data text-sm">
        <div className="text-right">
          <div className="text-[10px] uppercase text-[var(--text-2)]">Portfolio Value</div>
          <div className="text-[var(--text-0)] font-semibold" data-testid="total-value">
            {formatCurrency(totalValue)}
          </div>
        </div>
        <div className="text-right">
          <div className="text-[10px] uppercase text-[var(--text-2)]">Cash</div>
          <div className="text-[var(--text-0)]" data-testid="cash-balance">
            {formatCurrency(cashBalance)}
          </div>
        </div>
      </div>
    </header>
  );
}
