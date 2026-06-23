"use client";

import { cn } from "@/lib/utils";
import { CircleUserRound, PanelRightClose, PanelRightOpen } from "lucide-react";

export type ComposerRightSidebarProps = {
  expanded: boolean;
  onExpandedChange: (expanded: boolean) => void;

  profileActive: boolean;
  onProfileToggle: () => void;

  title?: string;
  children?: React.ReactNode;
};

export default function ComposerRightSidebar({
  expanded,
  onExpandedChange,
  profileActive,
  onProfileToggle,
  title = "Settings",
  children,
}: ComposerRightSidebarProps) {
  return (
    <aside
      className={cn(
        "bg-producer-bg-secondary border-l border-producer-border flex flex-col",
        "transition-all duration-300 ease-in-out overflow-hidden",
        "max-xl:hidden",
        expanded ? "w-[360px]" : "w-[60px]"
      )}
    >
      <div className="px-3 pt-6 pb-3 flex flex-col items-center gap-2">
        <button
          type="button"
          onClick={onProfileToggle}
          className={cn(
            "p-1.5 rounded transition-colors",
            profileActive
              ? "bg-blue-500/20 text-blue-400"
              : "hover:bg-white/10 text-producer-text-muted hover:text-producer-text-primary"
          )}
          aria-label="View profile"
          title={profileActive ? "Close profile" : "View profile"}
        >
          <CircleUserRound className="w-6 h-6" />
        </button>

        {!expanded ? (
          <button
            type="button"
            onClick={() => onExpandedChange(true)}
            className="p-1.5 hover:bg-white/10 rounded transition-colors"
            aria-label="Open settings panel"
            title="Open settings panel"
          >
            <PanelRightOpen className="w-5 h-5 text-producer-text-muted" />
          </button>
        ) : (
          <div className="w-full flex items-center justify-between mt-2">
            <span className="text-[13px] font-semibold text-producer-text-primary">{title}</span>
            <button
              type="button"
              onClick={() => onExpandedChange(false)}
              className="p-1.5 hover:bg-white/10 rounded transition-colors"
              aria-label="Collapse settings panel"
              title="Collapse settings panel"
            >
              <PanelRightClose className="w-[18px] h-[18px] text-producer-text-muted" />
            </button>
          </div>
        )}
      </div>

      {expanded && children}

      {!expanded && <div className="flex-1" />}

      <div className="p-2" />
    </aside>
  );
}
