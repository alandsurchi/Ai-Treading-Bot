"use client";

import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Settings2, SlidersHorizontal, Brain, FlaskConical, ShieldAlert, FolderOpen } from "lucide-react";

import { useToast } from "../../../components/ToastProvider";
import { useSettings } from "../../../hooks/useSettings";
import { patchPlatformPreferences, testMt5Connection } from "../../../services/settings";

type TabKey = "mt5" | "ai" | "trading" | "risk" | "knowledge";

const tabs: Array<{ key: TabKey; label: string; icon: React.ReactNode }> = [
  { key: "mt5", label: "MetaTrader 5", icon: <Settings2 className="h-4 w-4" /> },
  { key: "ai", label: "AI Settings", icon: <Brain className="h-4 w-4" /> },
  { key: "trading", label: "Trading Settings", icon: <FlaskConical className="h-4 w-4" /> },
  { key: "risk", label: "Risk Settings", icon: <ShieldAlert className="h-4 w-4" /> },
  { key: "knowledge", label: "Knowledge Settings", icon: <FolderOpen className="h-4 w-4" /> }
];

export default function SettingsPage() {
  const qc = useQueryClient();
  const toast = useToast();
  const settingsQuery = useSettings();
  const settings = settingsQuery.data;
  const [tab, setTab] = useState<TabKey>("mt5");

  const [mt5Login, setMt5Login] = useState("");
  const [mt5Password, setMt5Password] = useState("");
  const [mt5Server, setMt5Server] = useState("");
  // terminal path removed: users only need login/password/server

  const [ollamaUrl, setOllamaUrl] = useState("");
  const [ollamaModel, setOllamaModel] = useState("");
  const [ollamaTemperature, setOllamaTemperature] = useState("0.2");
  const [ollamaTimeoutSeconds, setOllamaTimeoutSeconds] = useState("120");

  const [strategySymbols, setStrategySymbols] = useState("");
  const [strategyTimeframes, setStrategyTimeframes] = useState("");
  const [strategyMinConfidence, setStrategyMinConfidence] = useState("65");
  const [strategyDefaultQuantity, setStrategyDefaultQuantity] = useState("0.1");
  const [executionMode, setExecutionMode] = useState<"demo" | "live">("demo");
  const [autoTradingEnabled, setAutoTradingEnabled] = useState(false);
  const [autoLearningEnabled, setAutoLearningEnabled] = useState(true);
  const [studyScheduleCron, setStudyScheduleCron] = useState("");

  const [riskMaxNotional, setRiskMaxNotional] = useState("");
  const [riskMinQuantity, setRiskMinQuantity] = useState("");
  const [riskMaxSpread, setRiskMaxSpread] = useState("");
  const [riskMaxSlippage, setRiskMaxSlippage] = useState("");
  const [riskDailyLossLimit, setRiskDailyLossLimit] = useState("");
  const [riskMaxDrawdownPercent, setRiskMaxDrawdownPercent] = useState("");

  const [researchAllowlistDomains, setResearchAllowlistDomains] = useState("");
  const [researchAllowlistGithub, setResearchAllowlistGithub] = useState("");
  const [knowledgeStorageDir, setKnowledgeStorageDir] = useState("");
  const [researchWorkspaceDir, setResearchWorkspaceDir] = useState("");
  const [researchReportsDir, setResearchReportsDir] = useState("");

  useEffect(() => {
    if (!settings) return;
    setMt5Login(settings.mt5_login != null ? String(settings.mt5_login) : "");
    setMt5Server(settings.mt5_server ?? "");
    setOllamaUrl(settings.ollama_url ?? "");
    setOllamaModel(settings.ollama_model ?? "");
    setOllamaTemperature(String(settings.ollama_temperature ?? 0.2));
    setOllamaTimeoutSeconds(String(settings.ollama_timeout_seconds ?? 120));
    setStrategySymbols(settings.strategy_symbols ?? "");
    setStrategyTimeframes(settings.strategy_timeframes ?? "");
    setStrategyMinConfidence(String(settings.strategy_min_confidence ?? 65));
    setStrategyDefaultQuantity(String(settings.strategy_default_quantity ?? 0.1));
    setExecutionMode(settings.execution_mode === "live" ? "live" : "demo");
    setAutoTradingEnabled(settings.auto_trading_enabled);
    setAutoLearningEnabled(settings.auto_learning_enabled);
    setStudyScheduleCron(settings.study_schedule_cron ?? "");
    setRiskMaxNotional(String(settings.risk_max_notional ?? 0));
    setRiskMinQuantity(String(settings.risk_min_quantity ?? 0));
    setRiskMaxSpread(String(settings.risk_max_spread ?? 0));
    setRiskMaxSlippage(String(settings.risk_max_slippage ?? 0));
    setRiskDailyLossLimit(settings.risk_daily_loss_limit != null ? String(settings.risk_daily_loss_limit) : "");
    setRiskMaxDrawdownPercent(settings.risk_max_drawdown_percent != null ? String(settings.risk_max_drawdown_percent) : "");
    setResearchAllowlistDomains(settings.research_allowlist_domains ?? "");
    setResearchAllowlistGithub(settings.research_allowlist_github ?? "");
    setKnowledgeStorageDir(settings.knowledge_storage_dir ?? "");
    setResearchWorkspaceDir(settings.research_workspace_dir ?? "");
    setResearchReportsDir(settings.research_reports_dir ?? "");
  }, [settings]);

  const saveMutation = useMutation({
    mutationFn: () =>
      patchPlatformPreferences({
        mt5_login: mt5Login.trim() ? parseInt(mt5Login, 10) : null,
        mt5_password: mt5Password.trim() ? mt5Password : null,
        mt5_server: mt5Server || null,
        
        ollama_url: ollamaUrl || null,
        ollama_model: ollamaModel || null,
        ollama_temperature: ollamaTemperature ? parseFloat(ollamaTemperature) : null,
        ollama_timeout_seconds: ollamaTimeoutSeconds ? parseInt(ollamaTimeoutSeconds, 10) : null,
        execution_mode: executionMode,
        auto_trading_enabled: autoTradingEnabled,
        auto_learning_enabled: autoLearningEnabled,
        study_schedule_cron: studyScheduleCron || null,
        strategy_symbols: strategySymbols,
        strategy_timeframes: strategyTimeframes,
        strategy_min_confidence: parseInt(strategyMinConfidence, 10) || 65,
        strategy_default_quantity: parseFloat(strategyDefaultQuantity) || 0.1,
        risk_max_notional: parseFloat(riskMaxNotional) || 0,
        risk_min_quantity: parseFloat(riskMinQuantity) || 0,
        risk_max_spread: parseFloat(riskMaxSpread) || 0,
        risk_max_slippage: parseFloat(riskMaxSlippage) || 0,
        risk_daily_loss_limit: riskDailyLossLimit ? parseFloat(riskDailyLossLimit) : null,
        risk_max_drawdown_percent: riskMaxDrawdownPercent ? parseFloat(riskMaxDrawdownPercent) : null,
        research_allowlist_domains: researchAllowlistDomains,
        research_allowlist_github: researchAllowlistGithub,
        knowledge_storage_dir: knowledgeStorageDir,
        research_workspace_dir: researchWorkspaceDir,
        research_reports_dir: researchReportsDir
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["settings"] });
      qc.invalidateQueries({ queryKey: ["command-center"] });
      toast.push({ title: "Settings saved", tone: "success" });
      setMt5Password("");
    },
    onError: (err: Error) => {
      toast.push({ title: "Save failed", description: err.message, tone: "error" });
    }
  });

  const mt5TestMutation = useMutation({
    mutationFn: () =>
      testMt5Connection({
        mt5_login: mt5Login.trim() ? parseInt(mt5Login, 10) : null,
        mt5_password: mt5Password || null,
        mt5_server: mt5Server || null,
        // terminal path removed
      }),
    onSuccess: (data) => {
      toast.push({
        title: data.success ? "MT5 connected" : "MT5 connection failed",
        description: data.message,
        tone: data.success ? "success" : "error"
      });
    },
    onError: (err: Error) => {
      toast.push({ title: "Test failed", description: err.message, tone: "error" });
    }
  });

  if (settingsQuery.isLoading) {
    return <section className="px-6 py-16 text-sm text-ink/60">Loading settings…</section>;
  }

  return (
    <section className="mx-auto max-w-6xl space-y-8 px-4 py-8 lg:px-8">
      <header className="rounded-[2rem] border border-ink/10 bg-white/85 p-6 shadow-sm">
        <p className="text-xs uppercase tracking-[0.35em] text-ink/50">Settings</p>
        <h1 className="mt-3 font-serif text-3xl font-semibold text-ink">Simple control tabs</h1>
        <p className="mt-2 max-w-3xl text-sm text-ink/70">
          Every key preference used by the bot is stored here and propagated into the live runtime.
        </p>
      </header>

      <div className="flex flex-wrap gap-2 rounded-[1.5rem] border border-ink/10 bg-white/85 p-3 shadow-sm">
        {tabs.map((item) => {
          const active = tab === item.key;
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => setTab(item.key)}
              className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition ${
                active ? "bg-night text-mist" : "bg-paper text-ink/70 hover:bg-ink/5"
              }`}
            >
              {item.icon}
              {item.label}
            </button>
          );
        })}
      </div>

      <div className="rounded-[2rem] border border-ink/10 bg-white/85 p-6 shadow-sm">
        {tab === "mt5" && (
          <SettingsSection title="MetaTrader 5" subtitle="Connection details for the Windows MT5 terminal.">
            <div className="grid gap-4 md:grid-cols-2">
              <Field label="Login"><input className={inputClass} value={mt5Login} onChange={(e) => setMt5Login(e.target.value)} /></Field>
              <Field label="Server"><input className={inputClass} value={mt5Server} onChange={(e) => setMt5Server(e.target.value)} /></Field>
              <Field label="Password" full><input type="password" className={inputClass} value={mt5Password} onChange={(e) => setMt5Password(e.target.value)} autoComplete="off" /></Field>
            </div>
            <div className="mt-4 flex gap-3">
              <button type="button" onClick={() => mt5TestMutation.mutate()} className="rounded-full bg-night px-4 py-2 text-sm text-mist disabled:opacity-50" disabled={mt5TestMutation.isPending}>Test connection</button>
              <button type="button" onClick={() => saveMutation.mutate()} className="rounded-full border border-ink/10 bg-white px-4 py-2 text-sm text-ink disabled:opacity-50" disabled={saveMutation.isPending}>Save changes</button>
            </div>
          </SettingsSection>
        )}

        {tab === "ai" && (
          <SettingsSection title="AI Settings" subtitle="Ollama controls the advisor that helps interpret signals and explain decisions.">
            <div className="grid gap-4 md:grid-cols-2">
              <Field label="Ollama URL"><input className={inputClass} value={ollamaUrl} onChange={(e) => setOllamaUrl(e.target.value)} /></Field>
              <Field label="Model name"><input className={inputClass} value={ollamaModel} onChange={(e) => setOllamaModel(e.target.value)} /></Field>
              <Field label="Temperature"><input className={inputClass} value={ollamaTemperature} onChange={(e) => setOllamaTemperature(e.target.value)} /></Field>
              <Field label="Timeout (seconds)"><input className={inputClass} value={ollamaTimeoutSeconds} onChange={(e) => setOllamaTimeoutSeconds(e.target.value)} /></Field>
            </div>
            <div className="mt-4 flex gap-3">
              <button type="button" onClick={() => saveMutation.mutate()} className="rounded-full bg-night px-4 py-2 text-sm text-mist disabled:opacity-50" disabled={saveMutation.isPending}>Save changes</button>
            </div>
          </SettingsSection>
        )}

        {tab === "trading" && (
          <SettingsSection title="Trading Settings" subtitle="Define the active strategy universe and execution defaults.">
            <div className="grid gap-4 md:grid-cols-2">
              <Field label="Symbols"><input className={inputClass} value={strategySymbols} onChange={(e) => setStrategySymbols(e.target.value)} /></Field>
              <Field label="Timeframes"><input className={inputClass} value={strategyTimeframes} onChange={(e) => setStrategyTimeframes(e.target.value)} /></Field>
              <Field label="Min confidence"><input className={inputClass} value={strategyMinConfidence} onChange={(e) => setStrategyMinConfidence(e.target.value)} /></Field>
              <Field label="Default lot size"><input className={inputClass} value={strategyDefaultQuantity} onChange={(e) => setStrategyDefaultQuantity(e.target.value)} /></Field>
            </div>
            <div className="mt-4 grid gap-4 md:grid-cols-3">
              <label className="rounded-2xl border border-ink/10 bg-paper/60 p-4 text-sm">
                <span className="text-xs uppercase tracking-[0.25em] text-ink/45">Execution mode</span>
                <select className="mt-2 w-full rounded-xl border border-ink/15 bg-white px-3 py-2" value={executionMode} onChange={(e) => setExecutionMode(e.target.value as "demo" | "live") }>
                  <option value="demo">Demo</option>
                  <option value="live">Live</option>
                </select>
              </label>
              <label className="rounded-2xl border border-ink/10 bg-paper/60 p-4 text-sm">
                <span className="text-xs uppercase tracking-[0.25em] text-ink/45">Auto trading</span>
                <select className="mt-2 w-full rounded-xl border border-ink/15 bg-white px-3 py-2" value={autoTradingEnabled ? "on" : "off"} onChange={(e) => setAutoTradingEnabled(e.target.value === "on")}>
                  <option value="off">Off</option>
                  <option value="on">On</option>
                </select>
              </label>
              <label className="rounded-2xl border border-ink/10 bg-paper/60 p-4 text-sm">
                <span className="text-xs uppercase tracking-[0.25em] text-ink/45">Auto learning</span>
                <select className="mt-2 w-full rounded-xl border border-ink/15 bg-white px-3 py-2" value={autoLearningEnabled ? "on" : "off"} onChange={(e) => setAutoLearningEnabled(e.target.value === "on")}>
                  <option value="off">Off</option>
                  <option value="on">On</option>
                </select>
              </label>
            </div>
            <div className="mt-4">
              <Field label="Study schedule cron (optional)" full><input className={inputClass} value={studyScheduleCron} onChange={(e) => setStudyScheduleCron(e.target.value)} /></Field>
            </div>
            <div className="mt-4">
              <button type="button" onClick={() => saveMutation.mutate()} className="rounded-full bg-night px-4 py-2 text-sm text-mist disabled:opacity-50" disabled={saveMutation.isPending}>Save changes</button>
            </div>
          </SettingsSection>
        )}

        {tab === "risk" && (
          <SettingsSection title="Risk Settings" subtitle="Hard limits that protect capital and keep the bot disciplined.">
            <div className="grid gap-4 md:grid-cols-2">
              <Field label="Max notional"><input className={inputClass} value={riskMaxNotional} onChange={(e) => setRiskMaxNotional(e.target.value)} /></Field>
              <Field label="Min quantity"><input className={inputClass} value={riskMinQuantity} onChange={(e) => setRiskMinQuantity(e.target.value)} /></Field>
              <Field label="Max spread"><input className={inputClass} value={riskMaxSpread} onChange={(e) => setRiskMaxSpread(e.target.value)} /></Field>
              <Field label="Max slippage"><input className={inputClass} value={riskMaxSlippage} onChange={(e) => setRiskMaxSlippage(e.target.value)} /></Field>
              <Field label="Daily loss limit"><input className={inputClass} value={riskDailyLossLimit} onChange={(e) => setRiskDailyLossLimit(e.target.value)} /></Field>
              <Field label="Max drawdown %"><input className={inputClass} value={riskMaxDrawdownPercent} onChange={(e) => setRiskMaxDrawdownPercent(e.target.value)} /></Field>
            </div>
            <div className="mt-4">
              <button type="button" onClick={() => saveMutation.mutate()} className="rounded-full bg-night px-4 py-2 text-sm text-mist disabled:opacity-50" disabled={saveMutation.isPending}>Save changes</button>
            </div>
          </SettingsSection>
        )}

        {tab === "knowledge" && (
          <SettingsSection title="Knowledge Settings" subtitle="Where study input lives and where reports are written.">
            <div className="grid gap-4 md:grid-cols-2">
              <Field label="Knowledge folder"><input className={inputClass} value={knowledgeStorageDir} onChange={(e) => setKnowledgeStorageDir(e.target.value)} /></Field>
              <Field label="Reports folder"><input className={inputClass} value={researchReportsDir} onChange={(e) => setResearchReportsDir(e.target.value)} /></Field>
              <Field label="Workspace folder"><input className={inputClass} value={researchWorkspaceDir} onChange={(e) => setResearchWorkspaceDir(e.target.value)} /></Field>
              <Field label="Study allowlist cron"><input className={inputClass} value={researchAllowlistDomains} onChange={(e) => setResearchAllowlistDomains(e.target.value)} /></Field>
              <Field label="GitHub allowlist" full><input className={inputClass} value={researchAllowlistGithub} onChange={(e) => setResearchAllowlistGithub(e.target.value)} /></Field>
            </div>
            <div className="mt-4">
              <button type="button" onClick={() => saveMutation.mutate()} className="rounded-full bg-night px-4 py-2 text-sm text-mist disabled:opacity-50" disabled={saveMutation.isPending}>Save changes</button>
            </div>
          </SettingsSection>
        )}
      </div>
    </section>
  );
}

function SettingsSection({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <section>
      <div>
        <h2 className="font-serif text-2xl text-ink">{title}</h2>
        <p className="mt-1 text-sm text-ink/65">{subtitle}</p>
      </div>
      <div className="mt-5">{children}</div>
    </section>
  );
}

function Field({ label, children, full = false }: { label: string; children: React.ReactNode; full?: boolean }) {
  return (
    <label className={`block ${full ? "md:col-span-2" : ""}`}>
      <span className="text-xs uppercase tracking-[0.25em] text-ink/45">{label}</span>
      <div className="mt-1">{children}</div>
    </label>
  );
}

const inputClass = "w-full rounded-2xl border border-ink/15 bg-white px-4 py-3 text-sm outline-none ring-teal/30 focus:ring-2";
