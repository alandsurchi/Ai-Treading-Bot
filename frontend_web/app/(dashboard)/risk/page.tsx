"use client";

import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ShieldAlert, SlidersHorizontal } from "lucide-react";

import { useToast } from "../../../components/ToastProvider";
import { useRiskLimits } from "../../../hooks/useRiskLimits";
import { patchPlatformPreferences, updateKillSwitch } from "../../../services/settings";

export default function RiskPage() {
  const qc = useQueryClient();
  const toast = useToast();
  const limitsQuery = useRiskLimits();
  const limits = limitsQuery.data;
  const [dailyLoss, setDailyLoss] = useState("");
  const [drawdown, setDrawdown] = useState("");
  const [maxSpread, setMaxSpread] = useState("");
  const [maxSlippage, setMaxSlippage] = useState("");
  const [maxNotional, setMaxNotional] = useState("");

  useEffect(() => {
    if (!limits) return;
    setDailyLoss(limits.risk_daily_loss_limit != null ? String(limits.risk_daily_loss_limit) : "");
    setDrawdown(limits.risk_max_drawdown_percent != null ? String(limits.risk_max_drawdown_percent) : "");
    setMaxSpread(String(limits.risk_max_spread));
    setMaxSlippage(String(limits.risk_max_slippage));
    setMaxNotional(String(limits.risk_max_notional));
  }, [limits]);

  const saveMutation = useMutation({
    mutationFn: () =>
      patchPlatformPreferences({
        risk_daily_loss_limit: dailyLoss ? parseFloat(dailyLoss) : null,
        risk_max_drawdown_percent: drawdown ? parseFloat(drawdown) : null,
        risk_max_spread: maxSpread ? parseFloat(maxSpread) : undefined,
        risk_max_slippage: maxSlippage ? parseFloat(maxSlippage) : undefined,
        risk_max_notional: maxNotional ? parseFloat(maxNotional) : undefined
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["risk-limits"] });
      qc.invalidateQueries({ queryKey: ["settings"] });
      toast.push({ title: "Risk limits saved", tone: "success" });
    },
    onError: (err: Error) => {
      toast.push({ title: "Save failed", description: err.message, tone: "error" });
    }
  });

  const killMutation = useMutation({
    mutationFn: (enabled: boolean) => updateKillSwitch(enabled),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["risk-limits"] });
      qc.invalidateQueries({ queryKey: ["settings"] });
      toast.push({ title: "Kill switch updated", tone: "success" });
    }
  });

  return (
    <section className="mx-auto max-w-6xl space-y-8 px-4 py-8 lg:px-8">
      <header className="rounded-[2rem] border border-ink/10 bg-white/85 p-6 shadow-sm">
        <p className="text-xs uppercase tracking-[0.35em] text-ink/50">Risk</p>
        <h1 className="mt-3 font-serif text-3xl font-semibold text-ink">Risk controls</h1>
        <p className="mt-2 max-w-3xl text-sm text-ink/70">
          Keep the bot disciplined. Adjust guardrails here and flip the kill switch when needed.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="rounded-[2rem] border border-ink/10 bg-white/85 p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-5 w-5 text-teal" />
            <div>
              <p className="text-xs uppercase tracking-[0.35em] text-ink/45">Current Limits</p>
              <h2 className="mt-1 font-serif text-2xl text-ink">Hard guardrails</h2>
            </div>
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <RiskCard label="Max Notional" value={limits ? limits.risk_max_notional.toLocaleString() : "—"} />
            <RiskCard label="Min Quantity" value={limits ? limits.risk_min_quantity.toString() : "—"} />
            <RiskCard label="Max Spread" value={limits ? limits.risk_max_spread.toString() : "—"} />
            <RiskCard label="Max Slippage" value={limits ? limits.risk_max_slippage.toString() : "—"} />
            <RiskCard label="Execution Mode" value={limits ? limits.execution_mode.toUpperCase() : "—"} />
            <RiskCard label="Kill Switch" value={limits ? (limits.kill_switch_enabled ? "ENABLED" : "DISABLED") : "—"} tone={limits?.kill_switch_enabled ? "ember" : "teal"} />
          </div>
        </div>

        <div className="rounded-[2rem] border border-ink/10 bg-night p-6 text-mist shadow-sm">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-ember" />
            <div>
              <p className="text-xs uppercase tracking-[0.35em] text-mist/50">Control Panel</p>
              <h2 className="mt-1 font-serif text-2xl text-mist">Adjust limits</h2>
            </div>
          </div>

          <div className="mt-5 space-y-3 text-sm">
            <label className="block">
              <span className="text-xs uppercase tracking-[0.25em] text-mist/45">Daily loss limit</span>
              <input className="mt-1 w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-mist" value={dailyLoss} onChange={(e) => setDailyLoss(e.target.value)} />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-[0.25em] text-mist/45">Max drawdown %</span>
              <input className="mt-1 w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-mist" value={drawdown} onChange={(e) => setDrawdown(e.target.value)} />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-[0.25em] text-mist/45">Max spread</span>
              <input className="mt-1 w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-mist" value={maxSpread} onChange={(e) => setMaxSpread(e.target.value)} />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-[0.25em] text-mist/45">Max slippage</span>
              <input className="mt-1 w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-mist" value={maxSlippage} onChange={(e) => setMaxSlippage(e.target.value)} />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-[0.25em] text-mist/45">Max notional</span>
              <input className="mt-1 w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-mist" value={maxNotional} onChange={(e) => setMaxNotional(e.target.value)} />
            </label>
          </div>

          <div className="mt-5 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => killMutation.mutate(!(limits?.kill_switch_enabled ?? false))}
              className={`rounded-full px-4 py-2 text-sm font-medium ${limits?.kill_switch_enabled ? "bg-ember text-mist" : "bg-emerald-500 text-night"}`}
              disabled={killMutation.isPending}
            >
              {limits?.kill_switch_enabled ? "Disable kill switch" : "Enable kill switch"}
            </button>
            <button
              type="button"
              onClick={() => saveMutation.mutate()}
              className="rounded-full border border-white/15 bg-white/10 px-4 py-2 text-sm font-medium text-mist"
              disabled={saveMutation.isPending}
            >
              Save limits
            </button>
          </div>
        </div>
      </div>

      {limitsQuery.isError && (
        <div className="rounded-2xl border border-ember/30 bg-ember/10 p-4 text-sm text-ink/70">
          Risk limits are unavailable. Check API connectivity.
        </div>
      )}
    </section>
  );
}

function RiskCard({ label, value, tone = "ink" }: { label: string; value: string; tone?: "ink" | "teal" | "ember" }) {
  const color = tone === "ember" ? "text-ember" : tone === "teal" ? "text-teal" : "text-ink";
  return (
    <div className="rounded-2xl border border-ink/10 bg-paper/70 p-4">
      <p className="text-xs uppercase tracking-[0.3em] text-ink/45">{label}</p>
      <p className={`mt-2 font-serif text-2xl ${color}`}>{value}</p>
    </div>
  );
}
