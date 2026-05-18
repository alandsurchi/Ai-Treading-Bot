"use client";

import type { ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { FileText, GitBranch, Lightbulb, Search } from "lucide-react";

import { getLearningFeed } from "../../../services/learningHub";

export default function LearningReportsPage() {
  const [search, setSearch] = useState("");
  const [debounced, setDebounced] = useState("");
  const feedQuery = useQuery({
    queryKey: ["learning-feed", debounced],
    queryFn: () => getLearningFeed(debounced || undefined)
  });

  useEffect(() => {
    const t = window.setTimeout(() => setDebounced(search.trim()), 350);
    return () => window.clearTimeout(t);
  }, [search]);

  const data = feedQuery.data;

  return (
    <section className="mx-auto max-w-6xl space-y-8 px-4 py-8 lg:px-8">
      <header className="space-y-3">
        <p className="text-xs uppercase tracking-[0.35em] text-ink/50">Learning Reports</p>
        <h1 className="font-serif text-3xl font-semibold text-ink">What the bot absorbed</h1>
        <p className="max-w-2xl text-sm text-ink/70">
          Document summaries, research, repository reviews, learning events, and strategy
          hints — all in one stream.
        </p>
        <div className="relative max-w-md">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink/40" />
          <input
            className="w-full rounded-2xl border border-ink/15 bg-white py-3 pl-10 pr-4 text-sm outline-none ring-teal/30 focus:ring-2"
            placeholder="Search titles and summaries…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </header>

      {feedQuery.isLoading ? (
        <p className="text-sm text-ink/55">Loading learning feed…</p>
      ) : feedQuery.isError ? (
        <p className="text-sm text-rose-700">Could not load reports.</p>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <ReportBlock
            icon={<FileText className="h-4 w-4" />}
            title="Documents"
            items={data?.documents ?? []}
            render={(d) => (
              <article key={d.id} className="rounded-2xl border border-ink/10 bg-white/80 p-4">
                <p className="text-xs uppercase tracking-widest text-ink/45">{d.source_type}</p>
                <h3 className="mt-2 font-serif text-lg text-ink">{d.title}</h3>
                <p className="mt-2 line-clamp-4 text-sm text-ink/70">{d.summary ?? "—"}</p>
              </article>
            )}
          />
          <ReportBlock
            icon={<FileText className="h-4 w-4" />}
            title="Research reports"
            items={data?.reports ?? []}
            render={(r) => (
              <article key={r.id} className="rounded-2xl border border-ink/10 bg-white/80 p-4">
                <p className="text-xs uppercase tracking-widest text-ink/45">{r.report_type}</p>
                <h3 className="mt-2 font-serif text-lg text-ink">{r.title}</h3>
                <p className="mt-2 text-sm text-ink/70">{r.summary ?? ""}</p>
                <details className="mt-3 text-xs text-ink/60">
                  <summary className="cursor-pointer text-teal">Full report</summary>
                  <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap rounded-lg bg-paper p-3">
                    {r.content}
                  </pre>
                </details>
              </article>
            )}
          />
          <ReportBlock
            icon={<GitBranch className="h-4 w-4" />}
            title="GitHub analyses"
            items={data?.repos ?? []}
            render={(x) => (
              <article key={x.id} className="rounded-2xl border border-ink/10 bg-white/80 p-4">
                <h3 className="font-mono text-sm text-ink">{x.repo_url}</h3>
                <p className="mt-2 text-xs text-ink/50">{x.status}</p>
                <p className="mt-2 text-sm text-ink/70">{x.summary ?? ""}</p>
              </article>
            )}
          />
          <ReportBlock
            icon={<Lightbulb className="h-4 w-4" />}
            title="Strategy suggestions"
            items={data?.strategy_suggestions ?? []}
            render={(s, i) => (
              <article key={`${s.title}-${i}`} className="rounded-2xl border border-ink/10 bg-white/80 p-4">
                <h3 className="font-serif text-lg text-ink">{s.title}</h3>
                <p className="mt-2 text-sm text-ink/75">{s.recommendation}</p>
                <p className="mt-2 text-xs text-ink/50">Confidence {s.confidence}%</p>
                <p className="mt-1 text-xs text-ink/55">{s.rationale}</p>
              </article>
            )}
          />
          <div className="lg:col-span-2">
            <ReportBlock
              icon={<Lightbulb className="h-4 w-4" />}
              title="Learning events"
              items={data?.learning_events ?? []}
              render={(e) => (
                <article key={e.id} className="rounded-2xl border border-ink/10 bg-white/80 p-4">
                  <p className="text-xs uppercase tracking-widest text-ink/45">{e.event_type}</p>
                  <pre className="mt-2 max-h-40 overflow-auto text-xs text-ink/70">
                    {JSON.stringify(e.payload, null, 2)}
                  </pre>
                </article>
              )}
            />
          </div>
        </div>
      )}
    </section>
  );
}

function ReportBlock<T>({
  title,
  icon,
  items,
  render
}: {
  title: string;
  icon: React.ReactNode;
  items: T[];
  render: (item: T, index: number) => ReactNode;
}) {
  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2 text-ink">
        <span className="text-teal">{icon}</span>
        <h2 className="font-serif text-xl">{title}</h2>
      </div>
      <div className="space-y-3">
        {items.length === 0 ? (
          <p className="text-sm text-ink/55">Nothing here yet.</p>
        ) : (
          items.map((item, i) => render(item, i))
        )}
      </div>
    </div>
  );
}
