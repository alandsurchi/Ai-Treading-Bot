import { apiFetch } from "../lib/api";
import type { Account } from "../types/api";

export function getAccounts() {
  return apiFetch<Account[]>("/api/accounts/");
}
