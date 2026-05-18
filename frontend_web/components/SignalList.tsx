import SignalCard, { type SignalCardProps } from "./SignalCard";

type SignalListProps = {
  signals: SignalCardProps[];
};

export default function SignalList({ signals }: SignalListProps) {
  return (
    <div className="mt-6 space-y-4">
      {signals.map((signal) => (
        <SignalCard key={signal.pair} {...signal} />
      ))}
    </div>
  );
}
