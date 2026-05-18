import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";

export interface CommandCenterStatus {
  operational_mode: string;
  account_type_preference: string;
  selected_symbols: string[];
  knowledge_documents: number;
  github_repos_analyzed: number;
  strategies_available: number;
  signals_generated: number;
  trades_executed: number;
  closed_trades: number;
  win_rate: number;
  balance_estimate: number | null;
  equity_estimate: number | null;
  risk_kill_switch: boolean;
  execution_mode: string;
  auto_trading_enabled: boolean;
  last_command: string | null;
}

function getCommandCenterStatus() {
  return apiFetch<CommandCenterStatus>("/api/command-center/status");
}

export function useCommandCenter() {
  return useQuery({
    queryKey: ["command-center"],
    queryFn: getCommandCenterStatus,
    refetchInterval: 5000, // poll every 5s for live updates
  });
}
