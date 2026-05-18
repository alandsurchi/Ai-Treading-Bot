export type Account = {
  id: number;
  name: string;
  broker: string;
  environment: string;
  created_at: string;
};

export type MarketCandle = {
  id: number;
  symbol: string;
  timeframe: string;
  open_time: string;
  open: string | number;
  high: string | number;
  low: string | number;
  close: string | number;
  volume: number;
  created_at: string;
};

export type Trade = {
  id: number;
  account_id: number;
  symbol: string;
  side: string;
  quantity: string | number;
  entry_price: string | number;
  exit_price: string | number | null;
  status: string;
  opened_at: string;
  closed_at: string | null;
  pnl: string | number | null;
  created_at: string;
  stop_loss?: string | number | null;
  take_profit?: string | number | null;
  strategy_name?: string | null;
  confidence?: number | null;
  reasoning?: string | null;
  screenshot_url?: string | null;
  execution_mode?: string | null;
};

export type TradeJournalRow = Trade & {
  account_environment: string | null;
};

export type Signal = {
  id: number;
  symbol: string;
  bias: string;
  confidence: number;
  timeframe: string;
  rationale?: string | null;
  strategy: string;
  generated_at: string;
  created_at: string;
};

export type KnowledgeDocument = {
  id: number;
  source_type: string;
  title: string;
  content: string;
  summary?: string | null;
  file_path?: string | null;
  checksum?: string | null;
  tags: string[];
  meta: Record<string, unknown>;
  created_at: string;
};

export type KnowledgeSearchResult = {
  document_id: number;
  chunk_id: number;
  score: number;
  title: string;
  source_type: string;
  snippet: string;
};

export type ResearchAction = {
  id: number;
  action_type: string;
  target: string;
  status: string;
  message?: string | null;
  meta: Record<string, unknown>;
  created_at: string;
};

export type ResearchReport = {
  id: number;
  report_type: string;
  title: string;
  summary?: string | null;
  content: string;
  meta: Record<string, unknown>;
  created_at: string;
};

export type RepoIngestion = {
  id: number;
  repo_url: string;
  local_path?: string | null;
  status: string;
  summary?: string | null;
  purpose_tag?: string | null;
  meta: Record<string, unknown>;
  created_at: string;
};

export type StrategySuggestion = {
  title: string;
  recommendation: string;
  confidence: number;
  rationale: string;
};

export type AuditLog = {
  id: number;
  event_type: string;
  message: string;
  created_at: string;
};

export type Settings = {
  execution_mode: string;
  auto_trading_enabled: boolean;
  research_allowlist_domains: string;
  research_allowlist_github: string;
  knowledge_storage_dir: string;
  research_workspace_dir: string;
  research_reports_dir: string;
  kill_switch_enabled: boolean;
  mt5_login: number | null;
  mt5_password_set: boolean;
  mt5_server: string | null;
  mt5_path: string | null;
  risk_max_notional: number;
  risk_min_quantity: number;
  risk_max_spread: number;
  risk_max_slippage: number;
  risk_daily_loss_limit: number | null;
  risk_max_drawdown_percent: number | null;
  operational_mode: string;
  selected_symbols: string[];
  account_type_preference: string;
  auto_learning_enabled: boolean;
  study_schedule_cron: string | null;
  strategy_symbols: string;
  strategy_timeframes: string;
  strategy_min_confidence?: number;
  strategy_default_quantity?: number;
};

export type BacktestRun = {
  id: number;
  symbol: string;
  timeframe: string;
  strategy: string;
  status: string;
  summary?: string | null;
  metrics: Record<string, number>;
  started_at: string;
  completed_at?: string | null;
  created_at: string;
};
