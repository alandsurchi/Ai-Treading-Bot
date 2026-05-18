import { apiFetch } from "../lib/api";

export type TokenResponse = {
  access_token: string;
  token_type: string;
};

export async function login(email: string, password: string) {
  const formData = new URLSearchParams();
  formData.set("username", email);
  formData.set("password", password);

  return apiFetch<TokenResponse>("/api/auth/token", {
    method: "POST",
    body: formData.toString(),
    headers: { "Content-Type": "application/x-www-form-urlencoded" }
  });
}
