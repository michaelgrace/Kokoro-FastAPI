"use client";

import { cn } from "@/lib/utils";
import { ChevronDown, SquarePen } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

export type StudioAppLink = {
  id: string;
  label: string;
  href: string;
  description?: string;
  comingSoon?: boolean;
};

type StudioAppSwitcherProps = {
  apps: StudioAppLink[];
  currentAppId?: string;
  className?: string;
};

export function StudioAppSwitcher({ apps, currentAppId, className }: StudioAppSwitcherProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  const visibleApps = useMemo(() => {
    if (!currentAppId) return apps;
    return apps.filter((a) => a.id !== currentAppId);
  }, [apps, currentAppId]);

  return (
    <div className={cn("relative", className)}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="p-1.5 hover:bg-white/10 rounded transition-colors flex items-center gap-0.5"
        aria-label="Switch studio app"
        title="Switch to another studio"
      >
        <SquarePen className="w-[18px] h-[18px] text-white/70" />
        <ChevronDown className="w-3 h-3 text-white/50" />
      </button>

      {open && (
        <>
          <button
            type="button"
            className="fixed inset-0 z-[100] cursor-default"
            aria-label="Close app switcher"
            onClick={() => setOpen(false)}
          />
          <div className="absolute right-0 top-full mt-1 w-56 bg-[#1a1d29] border border-white/10 rounded-lg shadow-xl z-[101] py-1">
            {visibleApps.map((app) => {
              const disabled = Boolean(app.comingSoon);
              return (
                <button
                  key={app.id}
                  type="button"
                  onClick={() => {
                    if (disabled) return;
                    setOpen(false);
                    router.push(app.href);
                  }}
                  className={cn(
                    "block w-full px-3 py-2 text-left hover:bg-white/10 transition-colors",
                    disabled && "opacity-60 cursor-not-allowed"
                  )}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[13px] text-white">{app.label}</span>
                    {disabled && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/10 text-white/60">
                        Soon
                      </span>
                    )}
                  </div>
                  {app.description && (
                    <div className="text-[11px] text-white/50 mt-0.5">{app.description}</div>
                  )}
                </button>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
