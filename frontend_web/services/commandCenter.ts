import { apiFetch } from "../lib/api";

export type CommandStatus = {
  operational_mode: string;
  account_type_preference: string;
  selected_symbols: string[];
  knowledge_documents: number;
  github_repos_analyzed: number;
  strategies_available: number;
  backtests_completed: number;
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
  workflow_job_id?: number | null;
  workflow_status?: string | null;
  workflow_progress?: number;
  workflow_current_task?: string | null;
};

export type ActivityItem = {
  id: string;
  kind: string;
  title: string;
  subtitle: string | null;
  created_at: string;
};

export type CommandResult = {
  ok: boolean;
  message: string;
  detail?: Record<string, unknown> | null;
};

export function getCommandStatus() {
  return apiFetch<CommandStatus>("/api/command-center/status");
}

export function getCommandActivity(limit = 40) {
  return apiFetch<ActivityItem[]>(`/api/command-center/activity?limit=${limit}`);
}

export function sendCommandChat(text: string) {
  return apiFetch<CommandResult>("/api/command-center/chat", {
    method: "POST",
    body: JSON.stringify({ text })
  });
}

export function sendQuickAction(
  action:
    | "start_study"
    | "start_demo_trading"
    | "start_live_trading"
    | "run_backtest"
    | "stop_all"
    | "refresh_status"
) {
  return apiFetch<CommandResult>("/api/command-center/quick-action", {
    method: "POST",
    body: JSON.stringify({ action })
  });
}

export function patchUiPreferences(body: {
  selected_symbols?: string[];
  account_type_preference?: "demo" | "live";
}) {
  return apiFetch<CommandStatus>("/api/command-center/ui-preferences", {
    method: "PATCH",
    body: JSON.stringify(body)
  });
}
