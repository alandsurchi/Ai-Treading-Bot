"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { login } from "../../services/auth";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const token = await login(email, password);
      window.localStorage.setItem("apex_token", token.access_token);
      router.push("/command-center");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="relative min-h-screen bg-paper text-ink">
      <div className="mx-auto flex w-full max-w-lg flex-col gap-6 px-6 py-16">
        <div className="space-y-3">
          <p className="text-xs uppercase tracking-[0.4em] text-ink/60">
            Secure Access
          </p>
          <h1 className="text-4xl font-semibold">Welcome back.</h1>
          <p className="text-sm text-ink/70">
            Use your API credentials to unlock the Apex AI control room.
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-4 rounded-3xl border border-ink/10 bg-white/80 p-6"
        >
          <input
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="email"
            className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
          />
          <input
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="password"
            type="password"
            className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
          />
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-full bg-night px-6 py-3 text-sm text-mist"
          >
            {loading ? "Signing in..." : "Sign in"}
          </button>
          {error && (
            <div className="rounded-2xl border border-ember/30 bg-ember/10 p-3 text-xs text-ink/70">
              {error}
            </div>
          )}
        </form>

        <div className="text-xs text-ink/60">
          Need a user? Register with POST /api/auth/register and then sign in.
        </div>
      </div>
    </main>
  );
}
