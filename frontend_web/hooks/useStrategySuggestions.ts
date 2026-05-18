import { useQuery } from "@tanstack/react-query";

import { getStrategySuggestions } from "../services/research";

export function useStrategySuggestions() {
  return useQuery({
    queryKey: ["strategy-suggestions"],
    queryFn: getStrategySuggestions
  });
}
