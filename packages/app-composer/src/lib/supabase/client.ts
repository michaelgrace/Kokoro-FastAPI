import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";

function createNotConfiguredStubClient(): SupabaseClient {
  const subscription = { unsubscribe: () => {} };
  const notConfiguredError = { message: "Supabase is not configured" };

  return {
    auth: {
      getSession: async () => ({ data: { session: null }, error: null }),
      onAuthStateChange: () => ({ data: { subscription }, error: null }),
      getUser: async () => ({ data: { user: null }, error: null }),
      signUp: async () => ({ data: { user: null, session: null }, error: notConfiguredError }),
      signInWithPassword: async () => ({ data: { user: null, session: null }, error: notConfiguredError }),
      signInWithOAuth: async () => ({ data: { provider: null, url: null }, error: notConfiguredError }),
      signInWithOtp: async () => ({ data: { user: null, session: null }, error: notConfiguredError }),
      verifyOtp: async () => ({ data: { user: null, session: null }, error: notConfiguredError }),
      exchangeCodeForSession: async () => ({ data: { user: null, session: null }, error: notConfiguredError }),
      signOut: async () => ({ error: notConfiguredError }),
      updateUser: async () => ({
        data: { user: null },
        error: notConfiguredError,
      }),
    },
  } as unknown as SupabaseClient;
}

export const createClient = (): SupabaseClient => {
  const windowSupabaseUrl =
    typeof window === "undefined"
      ? undefined
      : (window as unknown as { __CREATORSTUDIO_SUPABASE_URL?: string }).__CREATORSTUDIO_SUPABASE_URL;
  const windowSupabaseAnonKey =
    typeof window === "undefined"
      ? undefined
      : (window as unknown as { __CREATORSTUDIO_SUPABASE_ANON_KEY?: string })
          .__CREATORSTUDIO_SUPABASE_ANON_KEY;

  const url = process.env.NEXT_PUBLIC_SUPABASE_URL || windowSupabaseUrl;
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || windowSupabaseAnonKey;

  if (!url || !anonKey) {
    if (typeof window !== "undefined") {
      console.error(
        "Supabase is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY."
      );
    }

    return createNotConfiguredStubClient();
  }

  return createBrowserClient(url, anonKey);
};
