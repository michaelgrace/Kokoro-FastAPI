import LoginForm from "@/components/LoginForm/LoginForm";
import { createClient } from "@/lib/supabase/server";
import { Metadata } from "next";
import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Sign In | Creators Studio AI",
  description: "Sign in to your Creators Studio AI account",
};

function safeNextPath(value: string | null | undefined): string {
  if (!value) return "/composer";
  if (value.startsWith("/")) return value;
  return "/composer";
}

export default async function Login({
  searchParams,
}: {
  searchParams: Promise<{ next?: string }>;
}) {
  const sp = await searchParams;
  const nextPath = safeNextPath(sp?.next);

  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (user) {
    redirect(nextPath);
  }

  return <LoginForm nextPath={nextPath} />;
}
