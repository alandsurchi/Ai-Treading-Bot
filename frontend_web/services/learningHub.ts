import { apiFetch } from "../lib/api";

export type LearningFeed = {
  documents: Array<{
    id: number;
    title: string;
    summary: string | null;
    source_type: string;
    created_at: string;
  }>;
  reports: Array<{
    id: number;
    report_type: string;
    title: string;
    summary: string | null;
    created_at: string;
    content: string;
  }>;
  repos: Array<{
    id: number;
    repo_url: string;
    summary: string | null;
    status: string;
    created_at: string;
  }>;
  learning_events: Array<{
    id: number;
    event_type: string;
    payload: Record<string, unknown>;
    created_at: string;
  }>;
  strategy_suggestions: Array<{
    title: string;
    recommendation: string;
    confidence: number;
    rationale: string;
  }>;
};

export function getLearningFeed(search?: string) {
  const q = search ? `?search=${encodeURIComponent(search)}` : "";
  return apiFetch<LearningFeed>(`/api/learning-hub/feed${q}`);
}
