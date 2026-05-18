type MetricTileProps = {
  label: string;
  value: string;
  delta: string;
};

export default function MetricTile({ label, value, delta }: MetricTileProps) {
  return (
    <div className="rounded-2xl border border-ink/10 bg-white/70 p-4 shadow-[0_20px_50px_rgba(17,24,39,0.08)]">
      <p className="text-xs uppercase tracking-[0.3em] text-ink/50">{label}</p>
      <p className="mt-3 text-2xl font-semibold text-night">{value}</p>
      <p className="mt-1 text-xs text-ink/60">{delta}</p>
    </div>
  );
}
