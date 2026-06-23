// Centralized polling configuration for UI (env-overridable, testable)
// Purpose: avoid hardcoded refreshInterval values throughout the UI.

export type PollKey = 'ytPlaylistsQueue';

const DEFAULTS: Record<PollKey, number> = {
  // Default is intentionally conservative — keep backend and browser load low.
  ytPlaylistsQueue: Number(process.env.NEXT_PUBLIC_QUEUE_POLL_MS) || 30000,
};

export function getPollInterval(key: PollKey): number {
  return DEFAULTS[key];
}

// SWR-friendly options factory. Adjusts deduping and visibility behavior.
export function swrPollingOptions(key: PollKey) {
  const refreshInterval = getPollInterval(key);
  return {
    refreshInterval,
    // Prevent duplicate requests from rapid revalidation; choose a sane floor.
    dedupingInterval: Math.max(60000, Math.floor(refreshInterval)),
    // Do not poll when tab is hidden (reduces background noise)
    refreshWhenHidden: false,
    // Keep revalidation on focus to surface up-to-date state when user returns
    revalidateOnFocus: true,
    revalidateOnReconnect: true,
  } as const;
}
