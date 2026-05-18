import { apiFetch } from "../lib/api";
import type {
  RepoIngestion,
  ResearchAction,
  ResearchReport,
  StrategySuggestion
} from "../types/api";

export type WebResearchPayload = {
  url: string;
  tags?: string[];
  notes?: string;
};

export type GitHubResearchPayload = {
  repo_url: string;
  purpose_tag?: string;
  tags?: string[];
};

export function startWebResearch(payload: WebResearchPayload) {
  return apiFetch<ResearchAction>("/api/research/web", {
    method: "POST",
    body: JSON.stringify({
      url: payload.url,
      tags: payload.tags ?? [],
      notes: payload.notes ?? null
    })
  });
}

export function startGitHubResearch(payload: GitHubResearchPayload) {
  return apiFetch<RepoIngestion>("/api/research/github", {
    method: "POST",
    body: JSON.stringify({
      repo_url: payload.repo_url,
      purpose_tag: payload.purpose_tag ?? null,
      tags: payload.tags ?? []
    })
  });
}

export function listResearchActions(limit = 50) {
  return apiFetch<ResearchAction[]>(`/api/research/actions?limit=${limit}`);
}

export function approveResearchAction(actionId: number) {
  return apiFetch<ResearchAction>(`/api/research/actions/${actionId}/approve`, {
    method: "POST"
  });
}

export function listResearchReports(limit = 50) {
  return apiFetch<ResearchReport[]>(`/api/research/reports?limit=${limit}`);
}

export function listRepoIngestions(limit = 50) {
  return apiFetch<RepoIngestion[]>(`/api/research/repos?limit=${limit}`);
}

export function getStrategySuggestions() {
  return apiFetch<StrategySuggestion[]>("/api/research/strategy-suggestions");
}
