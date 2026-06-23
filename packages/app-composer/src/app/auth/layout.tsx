import Link from "next/link";

export const dynamic = "force-dynamic";

export default async function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col bg-gradient-to-b from-[#1e1e2e] to-[#2b2d42]">
      <header className="w-full px-8 py-6">
        <div className="mx-auto flex max-w-md justify-center">
          <Link href="/composer" className="flex items-center gap-3 transition-opacity hover:opacity-80">
            <img src="/icon.svg" alt="CreatorStudio AI Logo" className="h-10 w-10" />
            <span className="text-xl font-semibold text-white">Creators Studio AI</span>
          </Link>
        </div>
      </header>

      <main className="flex flex-1 items-center justify-center px-6 py-8">
        <div className="w-full max-w-md">{children}</div>
      </main>

      <footer className="w-full px-8 py-6">
        <div className="mx-auto max-w-md text-center">
          <p className="text-sm text-gray-500">Composer standalone sign-in</p>
        </div>
      </footer>
    </div>
  );
}
