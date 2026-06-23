"use client";

import type { LucideIcon } from "lucide-react";
import { ChevronDown, CircleDot, PanelLeftClose, PanelLeftOpen, SquarePen } from "lucide-react";

export type StudioAppLink = {
  id: string;
  label: string;
  url: string;
  description: string;
  comingSoon?: boolean;
};

export type QuickActionItem = {
  id: string;
  label: string;
  icon?: LucideIcon;
  tooltip?: string;
  action?: () => void;
  isActive?: boolean;
  count?: number;
  isHeading?: boolean;
};

type KnowledgeBaseListItem = {
  id: string;
  name?: string;
  display_name?: string;
  total_videos?: number;
};

function isUnauthorizedError(error: unknown): boolean {
  if (!error || typeof error !== "object") return false;

  const status = (error as { status?: unknown }).status;
  return status === 401 || status === "401";
}

type Props = {
  chromeManaged?: boolean;
  isMounted: boolean;
  sidebarExpanded: boolean;
  setSidebarExpanded: (expanded: boolean) => void;

  studioMenuOpen?: boolean;
  setStudioMenuOpen?: (open: boolean) => void;

  currentAppId?: string;
  studioApps?: StudioAppLink[];

  quickActionItems: QuickActionItem[];

  kbLoading: boolean;
  kbError: unknown;
  knowledgeBases: KnowledgeBaseListItem[];
  selectedKbId: string | null;
  setSelectedKbId: (id: string | null) => void;

  setCurrentView: (view: "home" | "content-library" | "generated-scripts" | "studio" | "kb-upload" | "script-detail" | "transcript-editor" | "profile") => void;
  onComingSoon?: (label: string) => void;
  sidebarExpandedWidthPx?: number;
  sidebarCollapsedWidthPx?: number;
};

export default function ComposerLeftSidebar({
  chromeManaged = false,
  isMounted,
  sidebarExpanded,
  setSidebarExpanded,
  studioMenuOpen = false,
  setStudioMenuOpen = () => {},
  currentAppId = "composer",
  studioApps = [],
  quickActionItems,
  kbLoading,
  kbError,
  knowledgeBases,
  selectedKbId,
  setSelectedKbId,
  setCurrentView,
  onComingSoon = () => {},
  sidebarExpandedWidthPx = 240,
  sidebarCollapsedWidthPx = 60,
}: Props) {
  const hasKbError = Boolean(kbError);
  const kbAuthRequired = isUnauthorizedError(kbError);
  const expandedWidthClass = `w-[${sidebarExpandedWidthPx}px]`;
  const collapsedWidthClass = `w-[${sidebarCollapsedWidthPx}px]`;
  const outerPaddingClass = chromeManaged ? "" : sidebarExpanded ? "px-3" : "px-2";

  const body = sidebarExpanded ? (
    <>
      {/* Quick Actions Section */}
      <div
        className={`${outerPaddingClass} py-4 flex-shrink-0 bg-[#0E111B]`}
        suppressHydrationWarning
      >
        <div className="flex flex-col gap-1" suppressHydrationWarning>
          {quickActionItems.map((item) => {
            const IconComponent = item.icon;

            if (item.isHeading) {
              return (
                <div
                  key={item.id}
                  className="w-full flex items-center gap-2 px-2 py-2 rounded-md text-left text-white font-semibold text-[12px] tracking-tight mt-2"
                >
                  {IconComponent && <IconComponent className="w-4 h-4" />}
                  <span>{item.label}</span>
                </div>
              );
            }

            return (
              <button
                key={item.id}
                onClick={item.action}
                title={item.tooltip}
                className={`w-full flex items-center gap-2 px-2 py-2 rounded-md transition-colors text-left ${
                  item.isActive
                    ? "bg-white/10 text-white shadow-[0_0_0_1px_rgba(255,255,255,0.15)]"
                    : "text-white hover:bg-white/5"
                }`}
                type="button"
              >
                {IconComponent && <IconComponent className="w-4 h-4" />}
                <span className="text-[12px] font-semibold flex-1 text-left tracking-tight">
                  {item.label}
                </span>
                {typeof item.count === "number" && (
                  <span
                    className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-white/10 text-white/80"
                    suppressHydrationWarning
                  >
                    {isMounted ? item.count : "—"}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* KB List Section - only when expanded */}
      <div
        className={`${chromeManaged ? "" : "px-3"} pb-4 flex-1 overflow-y-auto bg-[#0E111B]`}
        suppressHydrationWarning
      >
        <div className="flex flex-col gap-1" suppressHydrationWarning>
          {/* Loading state */}
          {kbLoading && (
            <div className="text-center py-4 text-13 text-producer-text-muted">
              Loading...
            </div>
          )}

          {/* Error state */}
          {hasKbError && (
            <div className="py-4 text-center text-13">
              {kbAuthRequired ? (
                <div className="space-y-3 text-producer-text-muted">
                  <p>Sign in to load knowledge bases.</p>
                  <button
                    type="button"
                    className="rounded-md border border-white/15 px-3 py-1.5 text-[12px] font-semibold text-white transition-colors hover:bg-white/10"
                    onClick={() => {
                      window.location.href = "/auth/login?next=%2Fcomposer";
                    }}
                  >
                    Sign in
                  </button>
                </div>
              ) : (
                <p className="text-red-400">Failed to load knowledge bases</p>
              )}
            </div>
          )}

          {/* KB List */}
          {!kbLoading &&
            !hasKbError &&
            knowledgeBases.map((kb) => {
              const isActive = kb.id === selectedKbId;

              return (
                <button
                  key={kb.id}
                  type="button"
                  onClick={() => {
                    setSelectedKbId(kb.id);
                    setCurrentView("content-library");
                  }}
                  className={`w-full flex items-center justify-between gap-2 px-2 py-2 rounded-md border transition-all text-left text-[12px] font-semibold tracking-tight ${
                    isActive
                      ? "border-blue-500/60 bg-blue-500/10 shadow-[0_0_0_1px_rgba(37,99,235,0.2)] text-white"
                      : "border-transparent text-white hover:bg-white/5 hover:border-white/15"
                  }`}
                >
                  <span className="flex-1 truncate text-left">
                    {kb.display_name || kb.name}
                  </span>
                  <span className="text-[11px] font-semibold text-white/80 min-w-[26px] text-center">
                    {kb.total_videos || 0}
                  </span>
                </button>
              );
            })}
        </div>

        {/* Empty state */}
        {!kbLoading && !hasKbError && knowledgeBases.length === 0 && (
          <div className="text-center py-4 text-13 text-producer-text-muted">
            No knowledge bases yet.
            <br />
            Click YouTube or Documents to create one!
          </div>
        )}
      </div>

      <div className="flex-1" />
    </>
  ) : (
    <div className={`${outerPaddingClass} py-4 flex-shrink-0 bg-[#0E111B]`}>
      <div className="flex flex-col gap-1">
        {quickActionItems.map((item) => {
          const IconComponent = item.icon;
          if (!IconComponent) return null;

          return (
            <button
              key={item.id}
              onClick={item.action}
              title={item.tooltip || item.label}
              className={`w-full flex items-center justify-center py-2.5 rounded-md transition-colors ${
                item.isActive
                  ? "bg-white/10 text-white"
                  : "text-white/70 hover:bg-white/10 hover:text-white"
              }`}
              type="button"
            >
              <IconComponent className="w-5 h-5" />
            </button>
          );
        })}
      </div>
    </div>
  );

  if (chromeManaged) {
    return body;
  }

  return (
    <>
      {/* Mobile Backdrop - only when sidebar expanded on mobile */}
      {sidebarExpanded && (
        <div
          className="xl:hidden fixed inset-0 bg-black/50 z-40"
          onClick={() => setSidebarExpanded(false)}
        />
      )}

      {/* Left Sidebar - Copilot-style: Always visible, collapses to icons */}
      <aside
        suppressHydrationWarning
        className={`bg-[#0E111B] ${sidebarExpanded ? expandedWidthClass : collapsedWidthClass}
          ${sidebarExpanded ? "translate-x-0" : "-translate-x-full xl:translate-x-0"}
          fixed xl:relative left-0 top-0 h-full xl:h-auto z-50 xl:z-auto
          border-r border-producer-border flex flex-col
          transition-all duration-300 ease-in-out
        `}
      >
        {/* Logo & Header - Copilot style */}
        <div className="px-3 pt-6 pb-3 flex items-center justify-between bg-[#0E111B]">
          {/* Logo + Brand (expanded) or just Logo (collapsed) - clickable to go home */}
          <button
            onClick={() => setCurrentView("home")}
            className={`flex items-center gap-2 hover:opacity-80 transition-opacity ${sidebarExpanded ? "" : "justify-center w-full"}`}
            title="Go to home"
            type="button"
          >
            <CircleDot className="w-7 h-7 text-blue-400 flex-shrink-0" />
            {sidebarExpanded && (
              <span className="text-white font-semibold text-[15px]">Composer</span>
            )}
          </button>

          {/* Right side icons - only when expanded */}
          {sidebarExpanded && (
            <div className="flex items-center gap-1 relative">
              {/* Collapse sidebar */}
              <button
                onClick={() => setSidebarExpanded(false)}
                className="p-1.5 hover:bg-white/10 rounded transition-colors"
                aria-label="Collapse sidebar"
                title="Collapse sidebar"
                type="button"
              >
                <PanelLeftClose className="w-[18px] h-[18px] text-white/70" />
              </button>

              {/* Studio Switcher dropdown */}
              <div className="relative">
                <button
                  onClick={() => setStudioMenuOpen(!studioMenuOpen)}
                  className="p-1.5 hover:bg-white/10 rounded transition-colors flex items-center gap-0.5"
                  aria-label="Switch studio app"
                  title="Switch to another studio"
                  type="button"
                >
                  <SquarePen className="w-[18px] h-[18px] text-white/70" />
                  <ChevronDown className="w-3 h-3 text-white/50" />
                </button>

                {/* Dropdown menu */}
                {studioMenuOpen && (
                  <>
                    {/* Backdrop to close dropdown */}
                    <div
                      className="fixed inset-0 z-[100]"
                      onClick={() => setStudioMenuOpen(false)}
                    />
                    <div className="absolute right-0 top-full mt-1 w-56 bg-[#1a1d29] border border-white/10 rounded-lg shadow-xl z-[101] py-1">
                      {studioApps
                        .filter((app) => app.id !== currentAppId)
                        .map((app) => (
                          <button
                            key={app.id}
                            onClick={() => {
                              setStudioMenuOpen(false);
                              if (app.comingSoon) {
                                onComingSoon(app.label);
                              } else {
                                window.location.href = app.url;
                              }
                            }}
                            className="w-full px-3 py-2 text-left hover:bg-white/10 transition-colors group"
                            type="button"
                          >
                            <div className="flex items-center justify-between">
                              <span className="text-[13px] text-white">{app.label}</span>
                              {app.comingSoon && (
                                <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-400">
                                  Soon
                                </span>
                              )}
                            </div>
                            <div className="text-[11px] text-white/50 mt-0.5">
                              {app.description}
                            </div>
                          </button>
                        ))}
                    </div>
                  </>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Open Sidebar button - only when collapsed (Copilot style) */}
        {!sidebarExpanded && (
          <div className="px-2 py-2 bg-[#0E111B]">
            <button
              onClick={() => setSidebarExpanded(true)}
              className="w-full flex items-center justify-center py-2 rounded-md text-white/70 hover:bg-white/10 transition-colors"
              title="Open sidebar"
              type="button"
            >
              <PanelLeftOpen className="w-5 h-5" />
            </button>
          </div>
        )}

        {/* Quick Actions Section */}
        {body}
      </aside>
    </>
  );
}
