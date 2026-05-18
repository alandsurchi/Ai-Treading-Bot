"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { useKnowledgeDocuments } from "../../../hooks/useKnowledgeDocuments";
import { searchKnowledge, uploadKnowledgeDocument } from "../../../services/knowledge";

export default function KnowledgePage() {
  const queryClient = useQueryClient();
  const documentsQuery = useKnowledgeDocuments();
  const [file, setFile] = useState<File | null>(null);
  const [sourceType, setSourceType] = useState("upload");
  const [tags, setTags] = useState("");
  const [query, setQuery] = useState("");

  const uploadMutation = useMutation({
    mutationFn: async () => {
      if (!file) {
        throw new Error("Select a file to upload.");
      }
      const tagList = tags
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);
      return uploadKnowledgeDocument(file, sourceType, tagList);
    },
    onSuccess: () => {
      setFile(null);
      setTags("");
      queryClient.invalidateQueries({ queryKey: ["knowledge-documents"] });
    }
  });

  const documents = documentsQuery.data ?? [];

  const searchMutation = useMutation({
    mutationFn: () => searchKnowledge({ query, limit: 6 })
  });

  return (
    <section className="mx-auto grid w-full max-w-6xl gap-8 px-6 pb-20 pt-6 lg:grid-cols-[1.1fr_0.9fr]">
      <div className="rounded-3xl border border-ink/10 bg-white/80 p-6">
        <p className="text-xs uppercase tracking-[0.3em] text-ink/50">
          Knowledge Upload
        </p>
        <h1 className="mt-4 text-3xl font-semibold text-ink">
          Feed the intelligence engine.
        </h1>
        <p className="mt-3 text-sm text-ink/70">
          Upload PDFs, documents, markdown, and annotated charts. Everything is
          parsed, chunked, and indexed for RAG search.
        </p>

        <div className="mt-6 space-y-4">
          <input
            type="file"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
          />
          <div className="grid gap-4 md:grid-cols-2">
            <input
              value={sourceType}
              onChange={(event) => setSourceType(event.target.value)}
              placeholder="source_type (upload/web/github)"
              className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
            />
            <input
              value={tags}
              onChange={(event) => setTags(event.target.value)}
              placeholder="tags (comma separated)"
              className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
            />
          </div>
          <button
            onClick={() => uploadMutation.mutate()}
            className="rounded-full bg-night px-6 py-3 text-sm text-mist"
            disabled={uploadMutation.isPending}
          >
            {uploadMutation.isPending ? "Uploading..." : "Upload knowledge"}
          </button>
          {uploadMutation.isError && (
            <div className="rounded-2xl border border-ember/30 bg-ember/10 p-3 text-xs text-ink/70">
              {(uploadMutation.error as Error).message}
            </div>
          )}
        </div>
      </div>

      <div className="space-y-4">
        <div className="rounded-3xl border border-night/10 bg-night p-6 text-mist">
          <p className="text-xs uppercase tracking-[0.3em] text-mist/60">
            Recent Documents
          </p>
          <div className="mt-5 space-y-3 text-sm">
            {documents.map((doc) => (
              <div
                key={doc.id}
                className="rounded-2xl border border-mist/10 bg-white/5 p-4"
              >
                <p className="text-xs uppercase tracking-[0.3em] text-mist/50">
                  {doc.source_type}
                </p>
                <p className="mt-2 text-base font-semibold text-white">
                  {doc.title}
                </p>
                <p className="mt-2 text-xs text-mist/70">
                  {doc.summary ?? "No summary available."}
                </p>
              </div>
            ))}
            {documents.length === 0 && (
              <p className="text-xs text-mist/60">
                No documents yet. Upload your first knowledge pack.
              </p>
            )}
          </div>
        </div>

        <div className="rounded-3xl border border-ink/10 bg-white/80 p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Knowledge Search
          </p>
          <div className="mt-4 flex gap-3">
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search for strategies, levels, or rules"
              className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
            />
            <button
              onClick={() => searchMutation.mutate()}
              className="rounded-full bg-night px-5 py-3 text-xs text-mist"
            >
              Search
            </button>
          </div>
          <div className="mt-4 space-y-3 text-sm text-ink/70">
            {(searchMutation.data ?? []).map((item) => (
              <div
                key={item.chunk_id}
                className="rounded-2xl border border-ink/10 bg-white/70 p-4"
              >
                <p className="text-xs uppercase tracking-[0.3em] text-ink/50">
                  {item.source_type}
                </p>
                <p className="mt-2 text-sm font-semibold text-ink">{item.title}</p>
                <p className="mt-2 text-xs text-ink/60">{item.snippet}</p>
              </div>
            ))}
            {searchMutation.isError && (
              <p className="text-xs text-ember-600">Search failed.</p>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
