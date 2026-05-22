"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FileText, Search } from "lucide-react";

import { listResearchReports } from "../../../services/research";

export default function LearningReportsPage() {
  const [search, setSearch] = useState("");
  const [reportType, setReportType] = useState<"all" | "learning" | "document" | "web" | "github">("all");
  const reportsQuery = useQuery({
    queryKey: ["research-reports", reportType],
    queryFn: () => listResearchReports(200)
  });

  const reports = useMemo(() => {
    const items = reportsQuery.data ?? [];
    const q = search.trim().toLowerCase();
    return items.filter((report) => {
      const typeOk = reportType === "all" ? true : report.report_type === reportType;
      if (!typeOk) return false;
      if (!q) return true;
      return [report.title, report.summary, report.content, report.report_type]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(q));
    });
  }, [reportsQuery.data, reportType, search]);

  return (
    <section className="mx-auto max-w-6xl space-y-8 px-4 py-8 lg:px-8">
      <header className="space-y-3">
        <p className="text-xs uppercase tracking-[0.35em] text-ink/50">Learning Reports</p>
        <h1 className="font-serif text-3xl font-semibold text-ink">Reports the bot actually generated</h1>
        <p className="max-w-3xl text-sm text-ink/70">
          Study summaries, document ingestions, web research, GitHub analyses, and performance reviews are listed here from the database.
        </p>
        <div className="flex flex-wrap gap-3 rounded-2xl border border-ink/10 bg-white/85 p-4 shadow-sm">
          <div className="relative min-w-[280px] flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink/40" />
            <input
              className="w-full rounded-xl border border-ink/15 bg-white py-3 pl-10 pr-4 text-sm outline-none ring-teal/30 focus:ring-2"
              placeholder="Search reports, summaries, or content…"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>
          <select
            className="rounded-xl border border-ink/15 bg-white px-3 py-3 text-sm"
            value={reportType}
            onChange={(event) => setReportType(event.target.value as typeof reportType)}
          >
            <option value="all">All types</option>
            <option value="learning">Learning</option>
            <option value="document">Document</option>
            <option value="web">Web</option>
            <option value="github">GitHub</option>
          </select>
        </div>
      </header>

      {reportsQuery.isLoading ? (
        <p className="text-sm text-ink/55">Loading reports…</p>
      ) : reportsQuery.isError ? (
        <p className="text-sm text-rose-700">Could not load reports.</p>
      ) : reports.length === 0 ? (
        <div className="rounded-3xl border border-ink/10 bg-white/85 p-8 text-sm text-ink/55">
          No reports match the current filters.
        </div>
      ) : (
        <div className="grid gap-4">
          {reports.map((report) => {
            const reportPath = (report.meta?.report_path as string | undefined) ?? null;
            return (
              <article key={report.id} className="rounded-[2rem] border border-ink/10 bg-white/90 p-6 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-2">
                    <div className="inline-flex items-center gap-2 rounded-full border border-teal/15 bg-teal/5 px-3 py-1 text-[11px] uppercase tracking-[0.3em] text-teal">
                      <FileText className="h-3.5 w-3.5" />
                      {report.report_type}
                    </div>
                    <h2 className="font-serif text-2xl text-ink">{report.title}</h2>
                    <p className="max-w-3xl text-sm text-ink/70">{report.summary ?? "No summary provided."}</p>
                  </div>
                  <div className="rounded-2xl border border-ink/10 bg-paper/70 px-4 py-3 text-right text-xs text-ink/60">
                    <p className="uppercase tracking-[0.3em] text-ink/45">Saved</p>
                    <p className="mt-1">{new Date(report.created_at).toLocaleString()}</p>
                  </div>
                </div>

                <div className="mt-5 flex flex-wrap items-center gap-3 text-xs text-ink/55">
                  <span className="rounded-full border border-ink/10 px-3 py-1">ID #{report.id}</span>
                  {reportPath ? (
                    <a
                      href={`/api/research/reports/${report.id}/file`}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded-full border border-ink/10 px-3 py-1 text-teal hover:border-teal/30"
                    >
                      Open markdown file
                    </a>
                  ) : null}
                </div>

                <details className="mt-5 rounded-2xl border border-ink/10 bg-paper/60 p-4">
                  <summary className="cursor-pointer text-sm font-medium text-teal">Open markdown</summary>
                  <pre className="mt-4 max-h-[28rem] overflow-auto whitespace-pre-wrap rounded-2xl bg-white p-4 text-sm leading-6 text-ink shadow-inner">
                    {report.content}
                  </pre>
                </details>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
