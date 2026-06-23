import Link from "next/link";

export default function NotFound() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-[#0E111B] px-6 text-white">
      <div className="max-w-md text-center">
        <p className="mb-3 text-sm font-semibold uppercase tracking-[0.2em] text-white/50">
          404
        </p>
        <h1 className="mb-3 text-3xl font-semibold">Page not found</h1>
        <p className="mb-6 text-sm leading-6 text-white/60">
          The Composer page you requested is not available.
        </p>
        <Link
          href="/composer"
          className="inline-flex rounded-md border border-white/15 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-white/10"
        >
          Back to Composer
        </Link>
      </div>
    </main>
  );
}