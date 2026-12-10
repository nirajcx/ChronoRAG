"use client";
import { errorMessage, request } from "@/services/api";
import { useState, type FormEvent } from "react";
import { Layers3 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { type Account } from "@/types/api";
export default function Login() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      await request<Account>("/auth/login", "POST", {
        username: values.get("username"),
        password: values.get("password"),
      });
      window.location.replace("/dashboard");
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }
  return (
    <div className="grid min-h-screen bg-canvas text-ink place-items-center">
      <main className="w-full max-w-[490px] p-6">
        <section className="rounded-[14px] border border-line bg-panel p-[clamp(18px,3vw,36px)]">
          <div className="flex items-center gap-[9px] text-[22px] font-[680] tracking-[-1px]">
            <Layers3 className="text-[#45835e]" />
            ChronoRAG
          </div>
          <h1 className="mt-7 mb-[18px] text-4xl leading-[1.1] font-semibold tracking-[-0.055em]">
            Sign in
          </h1>
          <form
            className="mt-[18px] grid max-w-[500px] gap-4"
            onSubmit={submit}
          >
            <label className="grid gap-1.5 text-sm font-[550]">
              Username
              <input
                className="w-full rounded-md border border-line bg-canvas px-3 py-2.5 text-ink"
                required
                autoComplete="username"
                name="username"
                maxLength={80}
              />
            </label>
            <label className="grid gap-1.5 text-sm font-[550]">
              Password
              <input
                className="w-full rounded-md border border-line bg-canvas px-3 py-2.5 text-ink"
                required
                autoComplete="current-password"
                type="password"
                name="password"
                maxLength={512}
              />
            </label>
            {error && (
              <p className="mt-1 text-sm text-alert" role="alert">
                {error}
              </p>
            )}
            <Button variant="primary" disabled={busy}>
              {busy ? "Signing in…" : "Sign in"}
            </Button>
          </form>
        </section>
      </main>
    </div>
  );
}
