"use client";

import { useTheme } from "@/contexts/theme-context";
import { createClient } from "@/lib/supabase/client";
import { cn } from "@/lib/utils";
import {
  CircleUserRound,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  Settings,
  Sun
} from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { StudioAppLink, StudioAppSwitcher } from "./studio-app-switcher";

const SIDEBAR_COLLAPSED_WIDTH_CLASS = "w-[60px]";
const SIDEBAR_EXPANDED_WIDTH_CLASS = "w-[240px]";

export type StudioChromeProps = {
  appLabel: string;
  currentAppId?: string;
  apps?: StudioAppLink[];

  left?: React.ReactNode;
  right?: React.ReactNode;
  children: React.ReactNode;

  headerTitle?: React.ReactNode;
  headerActions?: React.ReactNode;

  /**
   * Optional controlled state. If provided, StudioChrome will render based on these values
   * and will call the corresponding change handlers instead of managing local state.
   */
  simpleView?: boolean;
  onSimpleViewChange?: (value: boolean) => void;
  leftExpanded?: boolean;
  onLeftExpandedChange?: (value: boolean) => void;
  rightExpanded?: boolean;
  onRightExpandedChange?: (value: boolean) => void;

  defaultSimpleView?: boolean;
  defaultLeftExpanded?: boolean;
  defaultRightExpanded?: boolean;

  storageKeys?: {
    simpleView?: string;
    leftExpanded?: string;
    rightExpanded?: string;
  };

  profileActive?: boolean;
  onProfileClick?: () => void;

  leftBodyClassName?: string;
  rightBodyClassName?: string;

  className?: string;
};

export function StudioChrome({
  appLabel,
  currentAppId,
  apps = [],
  left,
  right,
  children,
  headerTitle,
  headerActions,
  simpleView: simpleViewProp,
  onSimpleViewChange,
  leftExpanded: leftExpandedProp,
  onLeftExpandedChange,
  rightExpanded: rightExpandedProp,
  onRightExpandedChange,
  defaultSimpleView = true,
  defaultLeftExpanded = true,
  defaultRightExpanded = false,
  storageKeys,
  profileActive = false,
  onProfileClick,
  leftBodyClassName,
  rightBodyClassName,
  className,
}: StudioChromeProps) {
  const { theme, toggleTheme } = useTheme();

  const [isAuthed, setIsAuthed] = useState(false);

  useEffect(() => {
    const supabase = createClient();

    supabase.auth.getSession().then(({ data }) => {
      setIsAuthed(Boolean(data.session));
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setIsAuthed(Boolean(session));
    });

    return () => subscription.unsubscribe();
  }, []);

  const handleSignOut = async () => {
    try {
      await fetch("/auth/signout?next=/", { method: "POST" });
      window.location.assign("/");
    } catch {
      window.location.assign("/");
    }
  };

  const keys = useMemo(
    () => ({
      simpleView: storageKeys?.simpleView ?? "composer-simple-view",
      leftExpanded: storageKeys?.leftExpanded ?? "composer-sidebar-left",
      rightExpanded: storageKeys?.rightExpanded ?? "composer-sidebar-right",
    }),
    [storageKeys]
  );

  const [isHydrated, setIsHydrated] = useState(false);
  const [simpleView, setSimpleView] = useState<boolean>(defaultSimpleView);
  const [leftExpandedPref, setLeftExpandedPref] = useState<boolean>(defaultLeftExpanded);
  const [rightExpandedPref, setRightExpandedPref] = useState<boolean>(defaultRightExpanded);

  const isSimpleViewControlled = typeof simpleViewProp === "boolean";
  const isLeftExpandedControlled = typeof leftExpandedProp === "boolean";
  const isRightExpandedControlled = typeof rightExpandedProp === "boolean";

  useEffect(() => {
    if (isSimpleViewControlled || isLeftExpandedControlled || isRightExpandedControlled) {
      setIsHydrated(true);
      return;
    }

    const safeReadBool = (key: string): boolean | undefined => {
      try {
        const raw = window.localStorage.getItem(key);
        if (!raw) return undefined;
        const parsed = JSON.parse(raw);
        return typeof parsed === "boolean" ? parsed : undefined;
      } catch {
        return undefined;
      }
    };

    const storedSimpleView = safeReadBool(keys.simpleView);
    const storedLeftExpanded = safeReadBool(keys.leftExpanded);
    const storedRightExpanded = safeReadBool(keys.rightExpanded);

    if (storedSimpleView !== undefined) setSimpleView(storedSimpleView);
    if (storedLeftExpanded !== undefined) setLeftExpandedPref(storedLeftExpanded);
    if (storedRightExpanded !== undefined) setRightExpandedPref(storedRightExpanded);

    setIsHydrated(true);
  }, [
    isLeftExpandedControlled,
    isRightExpandedControlled,
    isSimpleViewControlled,
    keys.leftExpanded,
    keys.rightExpanded,
    keys.simpleView,
  ]);

  useEffect(() => {
    if (isSimpleViewControlled) return;
    if (!isHydrated) return;
    try {
      window.localStorage.setItem(keys.simpleView, JSON.stringify(simpleView));
    } catch {
      // ignore
    }
  }, [isHydrated, isSimpleViewControlled, keys.simpleView, simpleView]);

  useEffect(() => {
    if (isLeftExpandedControlled) return;
    if (!isHydrated) return;
    try {
      window.localStorage.setItem(keys.leftExpanded, JSON.stringify(leftExpandedPref));
    } catch {
      // ignore
    }
  }, [isHydrated, isLeftExpandedControlled, keys.leftExpanded, leftExpandedPref]);

  useEffect(() => {
    if (isRightExpandedControlled) return;
    if (!isHydrated) return;
    try {
      window.localStorage.setItem(keys.rightExpanded, JSON.stringify(rightExpandedPref));
    } catch {
      // ignore
    }
  }, [isHydrated, isRightExpandedControlled, keys.rightExpanded, rightExpandedPref]);

  const effectiveSimpleView = isSimpleViewControlled ? (simpleViewProp as boolean) : simpleView;
  const effectiveLeftExpandedPref = isLeftExpandedControlled
    ? (leftExpandedProp as boolean)
    : leftExpandedPref;
  const effectiveRightExpandedPref = isRightExpandedControlled
    ? (rightExpandedProp as boolean)
    : rightExpandedPref;

  const leftExpanded = !effectiveSimpleView && effectiveLeftExpandedPref;
  const rightExpanded = !effectiveSimpleView && effectiveRightExpandedPref;

  const setSimpleViewValue = (value: boolean) => {
    if (isSimpleViewControlled) {
      onSimpleViewChange?.(value);
      return;
    }
    setSimpleView(value);
  };

  const setLeftExpandedPrefValue = (value: boolean) => {
    if (isLeftExpandedControlled) {
      onLeftExpandedChange?.(value);
      return;
    }
    setLeftExpandedPref(value);
  };

  const setRightExpandedPrefValue = (value: boolean) => {
    if (isRightExpandedControlled) {
      onRightExpandedChange?.(value);
      return;
    }
    setRightExpandedPref(value);
  };

  const setLeftExpanded = (expanded: boolean) => {
    if (expanded) setSimpleViewValue(false);
    setLeftExpandedPrefValue(expanded);
  };

  const setRightExpanded = (expanded: boolean) => {
    if (expanded) setSimpleViewValue(false);
    setRightExpandedPrefValue(expanded);
  };

  const toggleViewMode = () => {
    if (effectiveSimpleView) {
      setSimpleViewValue(false);
      setLeftExpandedPrefValue(true);
      setRightExpandedPrefValue(true);
      return;
    }
    setSimpleViewValue(true);
    setLeftExpandedPrefValue(false);
    setRightExpandedPrefValue(false);
  };

  const gridColsClass = useMemo(() => {
    if (leftExpanded && rightExpanded) return "xl:grid-cols-[240px_1fr_360px]";
    if (leftExpanded && !rightExpanded) return "xl:grid-cols-[240px_1fr_60px]";
    if (!leftExpanded && rightExpanded) return "xl:grid-cols-[60px_1fr_360px]";
    return "xl:grid-cols-[60px_1fr_60px]";
  }, [leftExpanded, rightExpanded]);

  const loginNextPath = useMemo(() => {
    if (currentAppId) return `/${currentAppId}`;
    return "/composer";
  }, [currentAppId]);

  return (
    <div className={cn("min-h-screen bg-producer-bg-primary", className)} suppressHydrationWarning>
      <div
        className={cn(
          "grid grid-cols-1 min-h-screen max-w-[1920px] mx-auto",
          gridColsClass
        )}
      >
        {leftExpanded && (
          <div
            className="xl:hidden fixed inset-0 bg-black/50 z-40"
            onClick={() => setLeftExpanded(false)}
          />
        )}

        <aside
          suppressHydrationWarning
          className={cn(
            "bg-[#0E111B]",
            leftExpanded ? SIDEBAR_EXPANDED_WIDTH_CLASS : SIDEBAR_COLLAPSED_WIDTH_CLASS,
            leftExpanded ? "translate-x-0" : "-translate-x-full xl:translate-x-0",
            "fixed xl:relative left-0 top-0 h-full xl:h-auto z-50 xl:z-auto",
            "border-r border-producer-border flex flex-col",
            "overflow-hidden",
            "transition-all duration-300 ease-in-out"
          )}
        >
          <div className="px-3 pt-5 pb-3 flex items-center justify-between bg-[#0E111B]">
            <button
              type="button"
              className={cn(
                "flex items-center gap-2 hover:opacity-80 transition-opacity",
                leftExpanded ? "" : "justify-center w-full"
              )}
              title="Go to home"
            >
              {/* Old placeholder logo - kept for rollback */}
              {/* <CircleDot className="w-7 h-7 text-blue-400 flex-shrink-0" /> */}
              
              {/* New branded SVG logo */}
              <img src="/icon.svg" alt="Logo" className="w-7 h-7 flex-shrink-0" />
              
              {leftExpanded && <span className="text-white font-semibold text-[15px]">{appLabel}</span>}
            </button>

            {leftExpanded && (
              <div className="flex items-center gap-1 relative">
                <button
                  type="button"
                  onClick={() => setLeftExpanded(false)}
                  className="p-1.5 hover:bg-white/10 rounded transition-colors"
                  aria-label="Collapse sidebar"
                  title="Collapse sidebar"
                >
                  <PanelLeftClose className="w-[18px] h-[18px] text-white/70" />
                </button>

                {apps.length > 0 && (
                  <StudioAppSwitcher apps={apps} currentAppId={currentAppId} />
                )}
              </div>
            )}
          </div>

          {!leftExpanded && (
            <div className="px-2 py-2 bg-[#0E111B]">
              <button
                type="button"
                onClick={() => setLeftExpanded(true)}
                className="w-full flex items-center justify-center py-2 rounded-md text-white/70 hover:bg-white/10 transition-colors"
                title="Open sidebar"
              >
                <PanelLeftOpen className="w-5 h-5" />
              </button>
            </div>
          )}

          <div
            className={cn(
              leftBodyClassName ?? "py-4 flex-1 overflow-y-auto overflow-x-hidden bg-[#0E111B]",
              leftExpanded ? "px-3" : "px-2"
            )}
            suppressHydrationWarning
          >
            {left}
          </div>
        </aside>

  <main className="bg-producer-bg-primary overflow-auto px-6 pt-4 pb-6 min-w-0">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setLeftExpanded(true)}
                className="xl:hidden p-2 hover:bg-producer-hover rounded-lg transition-colors"
                title="Open Menu"
              >
                <Menu className="w-5 h-5" />
              </button>

              {headerTitle ?? (
                <h1 className="text-24 leading-7 font-bold text-producer-text-primary flex items-center gap-2">
                  <span>Creator Studio AI</span>
                </h1>
              )}
            </div>

            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={toggleTheme}
                className="w-10 h-10 bg-producer-card border border-producer-border rounded-full flex items-center justify-center hover:bg-producer-hover transition-all"
                aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
                title={theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
              >
                {theme === "dark" ? (
                  <Moon size={18} className="text-producer-text-primary" />
                ) : (
                  <Sun size={18} className="text-producer-text-primary" />
                )}
              </button>

              <button
                type="button"
                onClick={toggleViewMode}
                className="px-4 h-10 bg-producer-card border border-producer-border rounded-full flex items-center justify-center gap-2 hover:bg-producer-hover transition-all"
                aria-label={effectiveSimpleView ? "Switch to insights view" : "Switch to simple view"}
                title={effectiveSimpleView ? "Show Insights (mode details & sidebars)" : "Switch to Simple View (hide sidebars)"}
              >
                <Settings size={16} className="text-producer-text-primary" />
                <span className="text-13 font-semibold text-producer-text-primary hidden sm:inline">
                  {effectiveSimpleView ? "Insights" : "Simple View"}
                </span>
                <span className="text-13 font-semibold text-producer-text-primary sm:hidden">
                  {effectiveSimpleView ? "Insights" : "Simple"}
                </span>
              </button>

              {headerActions}

              {isAuthed ? (
                <button
                  type="button"
                  onClick={handleSignOut}
                  className="px-4 h-10 bg-producer-card border border-producer-border rounded-full flex items-center justify-center gap-2 hover:bg-producer-hover transition-all"
                  aria-label="Sign out"
                  title="Sign out"
                >
                  <CircleUserRound size={16} className="text-producer-text-primary" />
                  <span className="text-13 font-semibold text-producer-text-primary hidden sm:inline">
                    Sign out
                  </span>
                </button>
              ) : (
                <Link
                  href={`/auth/login?next=${encodeURIComponent(loginNextPath)}`}
                  className="px-4 h-10 bg-producer-card border border-producer-border rounded-full flex items-center justify-center gap-2 hover:bg-producer-hover transition-all"
                  aria-label="Sign in"
                  title="Sign in"
                >
                  <CircleUserRound size={16} className="text-producer-text-primary" />
                  <span className="text-13 font-semibold text-producer-text-primary hidden sm:inline">
                    Sign in
                  </span>
                </Link>
              )}
            </div>
          </div>

          {children}
        </main>

        <aside
          className={cn(
            "bg-producer-bg-secondary border-l border-producer-border flex flex-col transition-all duration-300 ease-in-out overflow-hidden max-xl:hidden",
            rightExpanded ? "w-[360px]" : "w-[60px]"
          )}
        >
          <div className="px-3 pt-6 pb-3 flex flex-col items-center gap-2">
            <button
              type="button"
              onClick={onProfileClick}
              className={cn(
                "p-1.5 rounded transition-colors",
                profileActive
                  ? "bg-blue-500/20 text-blue-400"
                  : "text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover"
              )}
              aria-label="View profile"
              title={profileActive ? "Close profile" : "View profile"}
            >
              <CircleUserRound className="w-6 h-6" />
            </button>

            {!rightExpanded ? (
              <button
                type="button"
                onClick={() => setRightExpanded(true)}
                className="p-1.5 rounded transition-colors hover:bg-producer-hover"
                aria-label="Open settings panel"
                title="Open settings panel"
              >
                <PanelRightOpen className="w-5 h-5 text-producer-text-muted" />
              </button>
            ) : (
              <div className="w-full flex items-center justify-between mt-2">
                <span className="text-[13px] font-semibold text-producer-text-primary">Settings</span>
                <button
                  type="button"
                  onClick={() => setRightExpanded(false)}
                  className="p-1.5 rounded transition-colors hover:bg-producer-hover"
                  aria-label="Collapse settings panel"
                  title="Collapse settings panel"
                >
                  <PanelRightClose className="w-[18px] h-[18px] text-producer-text-muted" />
                </button>
              </div>
            )}
          </div>

          {rightExpanded && (
            <div className={cn(rightBodyClassName ?? "p-4 flex-1 overflow-auto")}>
              {right}
            </div>
          )}

          {!rightExpanded && <div className="flex-1" />}

          <div className="p-2" />
        </aside>
      </div>
    </div>
  );
}
