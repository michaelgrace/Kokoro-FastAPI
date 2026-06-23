import { NextResponse } from "next/server";

import { getAdminEmailAllowlist } from "@/lib/auth/admin";

export async function GET() {
  const supabaseConfigured = Boolean(
    process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
  );

  const adminAllowlist = Array.from(getAdminEmailAllowlist());

  return NextResponse.json({
    supabaseConfigured,
    adminAllowlistConfigured: adminAllowlist.length > 0,
    adminAllowlistCount: adminAllowlist.length,
  });
}
