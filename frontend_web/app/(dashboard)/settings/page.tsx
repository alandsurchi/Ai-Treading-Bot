"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { useSettings } from "../../../hooks/useSettings";
import { patchPlatformPreferences, updateKillSwitch, testMt5Connection } from "../../../services/settings";
import { useToast } from "../../../components/ToastProvider";

export default function SettingsPage() {
  const qc = useQueryClient();
  const toast = useToast();
  const settingsQuery = useSettings();
  const s = settingsQuery.data;

  const [mt5Login, setMt5Login] = useState("");
  const [mt5Password, setMt5Password] = useState("");
  const [mt5Server, setMt5Server] = useState("");
  const [mt5Path, setMt5Path] = useState("");
  const [riskMaxNotional, setRiskMaxNotional] = useState("");
  const [riskMaxSpread, setRiskMaxSpread] = useState("");
  const [riskMaxSlippage, setRiskMaxSlippage] = useState("");
  const [riskDaily, setRiskDaily] = useState("");
  const [riskDd, setRiskDd] = useState("");
  const [domains, setDomains] = useState("");
  const [github, setGithub] = useState("");
  const [knowledgeDir, setKnowledgeDir] = useState("");
  const [workspaceDir, setWorkspaceDir] = useState("");
  const [reportsDir, setReportsDir] = useState("");
  const [strategySymbols, setStrategySymbols] = useState("");
  const [strategyTf, setStrategyTf] = useState("");
  const [minConfidence, setMinConfidence] = useState("65");
  const [defaultQty, setDefaultQty] = useState("0.1");
  const [autoTrade, setAutoTrade] = useState(false);
  const [autoLearn, setAutoLearn] = useState(true);
  const [studyCron, setStudyCron] = useState("");
  const [execMode, setExecMode] = useState<"demo" | "live">("demo");

  useEffect(() => {
    if (!s) return;
    setMt5Login(s.mt5_login != null ? String(s.mt5_login) : "");
    setMt5Server(s.mt5_server ?? "");
    setMt5Path(s.mt5_path ?? "");
    setRiskMaxNotional(String(s.risk_max_notional));
    setRiskMaxSpread(String(s.risk_max_spread));
    setRiskMaxSlippage(String(s.risk_max_slippage));
    setRiskDaily(s.risk_daily_loss_limit != null ? String(s.risk_daily_loss_limit) : "");
    setRiskDd(s.risk_max_drawdown_percent != null ? String(s.risk_max_drawdown_percent) : "");
    setDomains(s.research_allowlist_domains);
    setGithub(s.research_allowlist_github);
    setKnowledgeDir(s.knowledge_storage_dir);
    setWorkspaceDir(s.research_workspace_dir);
    setReportsDir(s.research_reports_dir);
    setStrategySymbols(s.strategy_symbols);
    setStrategyTf(s.strategy_timeframes);
    setMinConfidence(String(s.strategy_min_confidence ?? 65));
    setDefaultQty(String(s.strategy_default_quantity ?? 0.1));
    setAutoTrade(s.auto_trading_enabled);
    setAutoLearn(s.auto_learning_enabled);
    setStudyCron(s.study_schedule_cron ?? "");
    setExecMode(s.execution_mode === "live" ? "live" : "demo");
  }, [s]);

  const saveMutation = useMutation({
    mutationFn: patchPlatformPreferences,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["settings"] });
      qc.invalidateQueries({ queryKey: ["command-center"] });
      toast.push({ title: "Settings saved", tone: "success" });
    },
    onError: (e: Error) => {
      toast.push({ title: "Save failed", description: e.message, tone: "error" });
    }
  });

  const killMutation = useMutation({
    mutationFn: updateKillSwitch,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["settings"] })
  });

  const saveAll = () => {
    const payload: Record<string, unknown> = {
      mt5_server: mt5Server || null,
      mt5_path: mt5Path || null,
      research_allowlist_domains: domains,
      research_allowlist_github: github,
      knowledge_storage_dir: knowledgeDir,
      research_workspace_dir: workspaceDir,
      research_reports_dir: reportsDir,
      auto_trading_enabled: autoTrade,
      auto_learning_enabled: autoLearn,
      study_schedule_cron: studyCron || null,
      execution_mode: execMode,
      risk_max_notional: parseFloat(riskMaxNotional) || undefined,
      risk_max_spread: parseFloat(riskMaxSpread) || undefined,
      risk_max_slippage: parseFloat(riskMaxSlippage) || undefined,
      risk_daily_loss_limit: riskDaily ? parseFloat(riskDaily) : null,
      risk_max_drawdown_percent: riskDd ? parseFloat(riskDd) : null,
      strategy_symbols: strategySymbols,
      strategy_timeframes: strategyTf,
      strategy_min_confidence: parseInt(minConfidence, 10) || 65,
      strategy_default_quantity: parseFloat(defaultQty) || 0.1
    };
    const login = parseInt(mt5Login, 10);
    if (mt5Login.trim()) payload.mt5_login = login;
    else payload.mt5_login = null;
    if (mt5Password.trim()) payload.mt5_password = mt5Password;
    saveMutation.mutate(payload);
  };

  const testMt5Mutation = useMutation({
    mutationFn: testMt5Connection,
    onSuccess: (data) => {
      if (data.success) {
        toast.push({ title: "MT5 Connected", description: data.message, tone: "success" });
      } else {
        toast.push({ title: "MT5 Connection Failed", description: data.message, tone: "error" });
      }
    },
    onError: (e: Error) => {
      toast.push({ title: "Test Failed", description: e.message, tone: "error" });
    }
  });

  const handleTestMt5 = () => {
    testMt5Mutation.mutate({
      mt5_login: parseInt(mt5Login, 10) || null,
      mt5_password: mt5Password || null,
      mt5_server: mt5Server || null,
      mt5_path: mt5Path || null,
    });
  };

  if (settingsQuery.isLoading) {
    return (
      <section className="px-6 py-16 text-sm text-ink/60">Loading settings…</section>
    );
  }

  return (
    <section className="mx-auto max-w-5xl space-y-8 px-4 py-8 lg:px-8">
      <header>
        <p className="text-xs uppercase tracking-[0.35em] text-ink/50">Settings</p>
        <h1 className="font-serif text-3xl font-semibold text-ink">Secure configuration</h1>
        <p className="mt-2 text-sm text-ink/70">
          Values are stored in the platform preferences store and override environment
          defaults where supported.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-3xl border border-ink/10 bg-white/85 p-6 shadow-sm">
          <h2 className="font-serif text-xl text-ink">MetaTrader 5</h2>
          <div className="mt-4 space-y-3 text-sm">
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">Login</span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={mt5Login}
                onChange={(e) => setMt5Login(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Password {s?.mt5_password_set ? "(set — enter to replace)" : ""}
              </span>
              <input
                type="password"
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={mt5Password}
                onChange={(e) => setMt5Password(e.target.value)}
                autoComplete="off"
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">Server</span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={mt5Server}
                onChange={(e) => setMt5Server(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Terminal path
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={mt5Path}
                onChange={(e) => setMt5Path(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Default execution
              </span>
              <select
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={execMode}
                onChange={(e) => setExecMode(e.target.value as "demo" | "live")}
              >
                <option value="demo">Demo</option>
                <option value="live">Live</option>
              </select>
            </label>
            <div className="pt-2">
              <button
                type="button"
                onClick={handleTestMt5}
                disabled={testMt5Mutation.isPending}
                className="w-full rounded-xl border border-ink/10 bg-white px-4 py-2 text-center text-sm font-medium text-ink shadow-sm transition hover:bg-ink/5 disabled:opacity-50"
              >
                {testMt5Mutation.isPending ? "Testing..." : "Test MT5 Connection"}
              </button>
            </div>
          </div>
        </div>

        <div className="rounded-3xl border border-ink/10 bg-white/85 p-6 shadow-sm">
          <h2 className="font-serif text-xl text-ink">Risk</h2>
          <div className="mt-4 space-y-3 text-sm">
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Max notional
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={riskMaxNotional}
                onChange={(e) => setRiskMaxNotional(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">Max spread</span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={riskMaxSpread}
                onChange={(e) => setRiskMaxSpread(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">Max slippage</span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={riskMaxSlippage}
                onChange={(e) => setRiskMaxSlippage(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Daily loss limit
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={riskDaily}
                onChange={(e) => setRiskDaily(e.target.value)}
                placeholder="Optional"
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Max drawdown %
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={riskDd}
                onChange={(e) => setRiskDd(e.target.value)}
                placeholder="Optional"
              />
            </label>
            <div className="flex items-center justify-between rounded-xl border border-ink/10 px-3 py-3">
              <span>Kill switch</span>
              <button
                type="button"
                className="rounded-full bg-night px-4 py-2 text-xs text-mist"
                onClick={() => killMutation.mutate(!s?.kill_switch_enabled)}
              >
                {s?.kill_switch_enabled ? "Disable" : "Enable"}
              </button>
            </div>
          </div>
        </div>

        <div className="rounded-3xl border border-ink/10 bg-white/85 p-6 shadow-sm">
          <h2 className="font-serif text-xl text-ink">AI &amp; automation</h2>
          <div className="mt-4 space-y-3 text-sm">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={autoTrade}
                onChange={(e) => setAutoTrade(e.target.checked)}
              />
              Auto trading enabled
            </label>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={autoLearn}
                onChange={(e) => setAutoLearn(e.target.checked)}
              />
              Auto learning enabled
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Study schedule (cron)
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={studyCron}
                onChange={(e) => setStudyCron(e.target.value)}
                placeholder="e.g. 0 */6 * * *"
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Strategy symbols (override)
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={strategySymbols}
                onChange={(e) => setStrategySymbols(e.target.value)}
                placeholder="Leave blank to keep current"
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Strategy timeframes
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={strategyTf}
                onChange={(e) => setStrategyTf(e.target.value)}
                placeholder="e.g. H1,H4"
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Min trade confidence (0–100)
              </span>
              <input
                type="number"
                min={0}
                max={100}
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={minConfidence}
                onChange={(e) => setMinConfidence(e.target.value)}
                placeholder="e.g. 55"
              />
              <p className="mt-1 text-xs text-ink/40">Lower = more trades. 45–60 recommended for demo, 65+ for live.</p>
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Default lot size
              </span>
              <input
                type="number"
                step={0.01}
                min={0.01}
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={defaultQty}
                onChange={(e) => setDefaultQty(e.target.value)}
                placeholder="e.g. 0.1"
              />
            </label>
          </div>
        </div>

        <div className="rounded-3xl border border-ink/10 bg-white/85 p-6 shadow-sm">
          <h2 className="font-serif text-xl text-ink">Knowledge &amp; research</h2>
          <div className="mt-4 space-y-3 text-sm">
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Allowlist domains
              </span>
              <textarea
                className="mt-1 min-h-[72px] w-full rounded-xl border border-ink/15 px-3 py-2"
                value={domains}
                onChange={(e) => setDomains(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                GitHub allowlist
              </span>
              <textarea
                className="mt-1 min-h-[72px] w-full rounded-xl border border-ink/15 px-3 py-2"
                value={github}
                onChange={(e) => setGithub(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Knowledge folder
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={knowledgeDir}
                onChange={(e) => setKnowledgeDir(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Research workspace
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={workspaceDir}
                onChange={(e) => setWorkspaceDir(e.target.value)}
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-ink/45">
                Reports folder
              </span>
              <input
                className="mt-1 w-full rounded-xl border border-ink/15 px-3 py-2"
                value={reportsDir}
                onChange={(e) => setReportsDir(e.target.value)}
              />
            </label>
          </div>
        </div>
      </div>

      <div className="rounded-3xl border border-night/20 bg-night p-6 text-mist">
        <h2 className="font-serif text-xl">API token</h2>
        <p className="mt-2 text-sm text-mist/75">
          Tokens are issued from login and stored in this browser&apos;s localStorage under{" "}
          <code className="rounded bg-mist/10 px-1">apex_token</code>. Use the login page to
          refresh credentials; environment fallbacks apply for development only.
        </p>
      </div>

      <div className="flex justify-end">
        <button
          type="button"
          onClick={saveAll}
          disabled={saveMutation.isPending}
          className="rounded-2xl bg-teal px-8 py-3 text-sm font-semibold text-mist shadow-md transition hover:bg-teal/90 disabled:opacity-50"
        >
          {saveMutation.isPending ? "Saving…" : "Save all changes"}
        </button>
      </div>
    </section>
  );
}
