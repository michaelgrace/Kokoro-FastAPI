import { Toaster } from "@/components/ui/toaster";
import { ThemeProvider } from "@/contexts/theme-context";
import { cn } from "@/lib/utils";
import type { Metadata } from "next";
import { Bricolage_Grotesque } from "next/font/google";
import type React from "react"; // Import React
import "./globals.css";

// Force dynamic rendering so runtime env vars are available
export const dynamic = "force-dynamic";

const bricolageGrotesque = Bricolage_Grotesque({
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "Creators Studio AI",
  description:
    "Open Source Alternative to ShipFast - Launch your startup in days Not in weeks",
  keywords: [
    "saas",
    "boilerplate",
    "open source",
    "free",
    "open source shipfast",
    "creatorsstudioai",
    "creators studio ai",
    "made by creators studio ai",
    "free boilerplate",
    "github",
  ],
  icons: {
    icon: [{ url: "/icon.svg", type: "image/svg+xml" }],
    apple: [{ url: "/apple-touch-icon.png" }],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const supabaseUrl =
    process.env.NEXT_PUBLIC_SUPABASE_URL || process.env.SUPABASE_URL || "";
  const supabaseAnonKey =
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || process.env.SUPABASE_ANON_KEY || "";
  const siteUrl =
    process.env.NEXT_PUBLIC_SITE_URL || "";
  const stripePublishableKey =
    process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY || "";

  // Runtime injection script - must be before any React hydration
  const runtimeConfigScript = `window.__CREATORSTUDIO_SUPABASE_URL=${JSON.stringify(supabaseUrl)};window.__CREATORSTUDIO_SUPABASE_ANON_KEY=${JSON.stringify(supabaseAnonKey)};window.__CREATORSTUDIO_SITE_URL=${JSON.stringify(siteUrl)};window.__CREATORSTUDIO_STRIPE_PUBLISHABLE_KEY=${JSON.stringify(stripePublishableKey)};`;

  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{ __html: runtimeConfigScript }}
        />
      </head>
      <body className={cn(bricolageGrotesque.className, "antialiased")} suppressHydrationWarning>
        <ThemeProvider>
          {children}
          <Toaster />
        </ThemeProvider>
      </body>
    </html>
  );
}
