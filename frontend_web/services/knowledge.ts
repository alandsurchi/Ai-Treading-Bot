import { apiFetch } from "../lib/api";
import type { KnowledgeDocument, KnowledgeSearchResult } from "../types/api";

export type KnowledgeSearchPayload = {
  query: string;
  limit?: number;
};

export function uploadKnowledgeDocument(
  file: File,
  sourceType = "upload",
  tags: string[] = []
) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("source_type", sourceType);
  if (tags.length > 0) {
    formData.append("tags", tags.join(","));
  }

  return apiFetch<KnowledgeDocument>("/api/knowledge/upload", {
    method: "POST",
    body: formData
  });
}

export function listKnowledgeDocuments(limit = 50) {
  return apiFetch<KnowledgeDocument[]>(`/api/knowledge/documents?limit=${limit}`);
}

export function searchKnowledge(payload: KnowledgeSearchPayload) {
  return apiFetch<KnowledgeSearchResult[]>("/api/knowledge/search", {
    method: "POST",
    body: JSON.stringify({
      query: payload.query,
      limit: payload.limit ?? 8
    })
  });
}
