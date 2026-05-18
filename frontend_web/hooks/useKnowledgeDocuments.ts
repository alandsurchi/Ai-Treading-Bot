import { useQuery } from "@tanstack/react-query";

import { listKnowledgeDocuments } from "../services/knowledge";

export function useKnowledgeDocuments(limit = 50) {
  return useQuery({
    queryKey: ["knowledge-documents", limit],
    queryFn: () => listKnowledgeDocuments(limit)
  });
}
