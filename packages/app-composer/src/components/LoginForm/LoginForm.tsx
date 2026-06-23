"use client";

import { Button } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/client";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

export type LoginFormProps = {
  nextPath?: string;
};

export function LoginForm({ nextPath }: LoginFormProps) {
  const router = useRouter();
  const supabase = createClient();
  const showEmailMagicLink = false;

  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const { origin, next } = useMemo(() => {
    const runtimeSiteUrl = typeof window !== "undefined" ? (window as any).__CREATORSTUDIO_SITE_URL : "";
    const configuredOrigin = (runtimeSiteUrl || process.env.NEXT_PUBLIC_SITE_URL || "").trim();
    const resolvedOrigin = configuredOrigin || (typeof window !== "undefined" ? window.location.origin : "");
    const resolvedNext = nextPath && nextPath.startsWith("/") ? nextPath : "/composer";
    return { origin: resolvedOrigin, next: resolvedNext };
  }, [nextPath]);

  const handleGoogleSignIn = async () => {
    setStatus(null);

    const { error } = await supabase.auth.signInWithOAuth({
      provider: "google",
      options: {
        redirectTo: `${origin}/auth/callback?next=${encodeURIComponent(next)}`,
      },
    });

    if (error) {
      setStatus(error.message || "Could not start Google sign-in.");
    }
  };

  const handleEmailSignIn = async () => {
    const trimmed = email.trim();
    if (!trimmed) {
      setStatus("Enter your email to get a sign-in link.");
      return;
    }

    setSubmitting(true);
    setStatus(null);

    const { error } = await supabase.auth.signInWithOtp({
      email: trimmed,
      options: {
        emailRedirectTo: `${origin}/auth/callback?next=${encodeURIComponent(next)}`,
      },
    });

    setSubmitting(false);

    if (error) {
      setStatus(error.message || "Could not send sign-in email.");
      return;
    }

    setStatus("Check your email for a sign-in link.");
  };

  return (
    <div className="rounded-2xl border border-white/10 bg-[#2a2a3e] p-8 shadow-xl">
      <div className="mb-8 text-center">
        <h1 className="mb-2 text-2xl font-bold text-white">Welcome back</h1>
        <p className="text-gray-400">Sign in to continue to Composer</p>
      </div>

      <div className="space-y-4">
        <Button
          type="button"
          onClick={handleGoogleSignIn}
          className="flex h-12 w-full items-center justify-center gap-3 rounded-xl bg-white font-medium text-gray-900 transition-all hover:bg-gray-100"
        >
          Continue with Google
        </Button>

        {showEmailMagicLink && (
          <>
            <div className="relative my-6">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-white/10" />
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="bg-[#2a2a3e] px-4 text-gray-500">or</span>
              </div>
            </div>

            <div className="space-y-3">
              <input
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="h-12 w-full rounded-xl border border-white/10 bg-[#1e1e2e] px-4 text-white outline-none transition-all placeholder:text-gray-500 focus:border-purple-500 focus:ring-1 focus:ring-purple-500"
                placeholder="Enter your email"
                autoComplete="email"
                inputMode="email"
              />
              <Button
                type="button"
                variant="outline"
                className="h-12 w-full rounded-xl border-white/10 bg-transparent font-medium text-white transition-all hover:bg-white/5"
                onClick={handleEmailSignIn}
                disabled={submitting}
              >
                {submitting ? "Sending..." : "Email me a sign-in link"}
              </Button>
            </div>
          </>
        )}

        {status && <p className="text-center text-sm text-gray-400">{status}</p>}
      </div>

      <div className="mt-6 border-t border-white/10 pt-6">
        <Button
          type="button"
          variant="ghost"
          className="h-10 w-full rounded-xl text-gray-400 transition-all hover:bg-white/5 hover:text-white"
          onClick={() => router.push("/")}
        >
          Back to Composer
        </Button>
      </div>
    </div>
  );
}

export default LoginForm;
