type SignalCardProps = {
  pair: string;
  bias: string;
  confidence: number;
};

export default function SignalCard({ pair, bias, confidence }: SignalCardProps) {
  return (
    <div className="rounded-2xl border border-mist/10 bg-white/5 p-4">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-semibold text-mist">{pair}</p>
          <p className="text-xs uppercase tracking-[0.3em] text-mist/50">
            {bias}
          </p>
        </div>
        <p className="text-2xl font-semibold text-amber-300">{confidence}%</p>
      </div>
      <div className="mt-3 h-1.5 rounded-full bg-mist/10">
        <div
          className="h-1.5 rounded-full bg-amber-300"
          style={{ width: `${confidence}%` }}
        />
      </div>
    </div>
  );
}

export type { SignalCardProps };
