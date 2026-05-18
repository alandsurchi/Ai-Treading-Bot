type JournalRowProps = {
  title: string;
  subtitle: string;
  result: string;
  tone: "positive" | "negative";
};

const toneStyles = {
  positive: "text-emerald-600",
  negative: "text-rose-500"
};

export default function JournalRow({
  title,
  subtitle,
  result,
  tone
}: JournalRowProps) {
  return (
    <div className="flex items-center justify-between rounded-2xl bg-mist px-4 py-3">
      <div>
        <p className="text-ink">{title}</p>
        <p className="text-xs text-ink/60">{subtitle}</p>
      </div>
      <span className={toneStyles[tone]}>{result}</span>
    </div>
  );
}
