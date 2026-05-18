"use client";

import MetricTile from "../../../components/MetricTile";
import { useRiskLimits } from "../../../hooks/useRiskLimits";

export default function RiskPage() {
  const limitsQuery = useRiskLimits();
  const limits = limitsQuery.data;

  const guardrails = [
    {
      label: "Max Notional",
      value: limits ? limits.risk_max_notional.toLocaleString() : "--",
      delta: "limit"
    },
    {
      label: "Min Quantity",
      value: limits ? limits.risk_min_quantity.toString() : "--",
      delta: "floor"
    },
    {
      label: "Max Spread",
      value: limits ? limits.risk_max_spread.toString() : "--",
      delta: "ceiling"
    },
    {
      label: "Max Slippage",
      value: limits ? limits.risk_max_slippage.toString() : "--",
      delta: "ceiling"
    },
    {
      label: "Kill Switch",
      value: limits ? (limits.kill_switch_enabled ? "Enabled" : "Disabled") : "--",
      delta: "override"
    }
  ];

  return (
    <section className="mx-auto grid w-full max-w-6xl gap-8 px-6 pb-20 pt-6 lg:grid-cols-[1.1fr_0.9fr]">
      <div className="space-y-6">
        <div className="rounded-3xl border border-ink/10 bg-white/80 p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Risk Engine
          </p>
          <h1 className="mt-4 text-3xl font-semibold text-ink">
            Discipline before opportunity.
          </h1>
          <p className="mt-3 text-sm text-ink/70">
            All execution passes through hard guardrails and dynamic drawdown
            checks. The system remains disarmed unless confidence and volatility
            thresholds align.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          {guardrails.map((item) => (
            <MetricTile key={item.label} {...item} />
          ))}
          {limitsQuery.isError && (
            <div className="rounded-2xl border border-ember/30 bg-ember/10 p-4 text-xs text-ink/70">
              Risk limits are unavailable. Check API auth and connectivity.
            </div>
          )}
        </div>
      </div>

      <div className="space-y-6">
        <div className="rounded-3xl border border-night/10 bg-night p-6 text-mist">
          <p className="text-xs uppercase tracking-[0.3em] text-mist/60">
            Live Constraints
          </p>
          <div className="mt-6 space-y-4 text-sm">
            <div className="flex items-center justify-between">
              <span>Kill switch</span>
              <span
                className={
                  limits?.kill_switch_enabled
                    ? "text-rose-300"
                    : "text-emerald-300"
                }
              >
                {limits?.kill_switch_enabled ? "Engaged" : "Ready"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span>Exposure control</span>
              <span className="text-emerald-300">Armed</span>
            </div>
            <div className="flex items-center justify-between">
              <span>Connectivity</span>
              <span className="text-emerald-300">Stable</span>
            </div>
            <div className="flex items-center justify-between">
              <span>Execution mode</span>
              <span className="text-amber-300">
                {limits ? limits.execution_mode.toUpperCase() : "--"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span>Emergency hedge</span>
              <span className="text-amber-300">Standby</span>
            </div>
          </div>
        </div>

        <div className="rounded-3xl border border-ink/10 bg-white/70 p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Capital Allocation
          </p>
          <div className="mt-4 space-y-3 text-sm text-ink/70">
            <div className="flex items-center justify-between">
              <span>Risk per trade</span>
              <span>0.75%</span>
            </div>
            <div className="flex items-center justify-between">
              <span>Max correlation</span>
              <span>0.55</span>
            </div>
            <div className="flex items-center justify-between">
              <span>Volatility gate</span>
              <span>ATR &lt; 1.2x</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
