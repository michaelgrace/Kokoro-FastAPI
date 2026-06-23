"use client";

import { useEffect, useRef, useState } from "react";

// Grid icon component - renders a visual grid representation
function GridIcon({ columns, size = 18, active = false }: { columns: number; size?: number; active?: boolean }) {
  // Create a grid of small squares
  const gap = 1;
  const padding = 2;
  const totalSize = size - padding * 2;
  const squareSize = (totalSize - gap * (columns - 1)) / columns;
  
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {Array.from({ length: columns }).map((_, row) =>
        Array.from({ length: columns }).map((_, col) => (
          <rect
            key={`${row}-${col}`}
            x={padding + col * (squareSize + gap)}
            y={padding + row * (squareSize + gap)}
            width={squareSize}
            height={squareSize}
            rx={1}
            fill="currentColor"
            opacity={active ? 1 : 0.7}
          />
        ))
      )}
    </svg>
  );
}

interface GridColumnSelectorProps {
  value: number;
  onChange: (columns: number) => void;
  onActivate?: () => void;  // Called when grid view should be activated
  isActive?: boolean;       // Whether grid view is currently active
  minColumns?: number;
  maxColumns?: number;
  className?: string;
}

export default function GridColumnSelector({
  value,
  onChange,
  onActivate,
  isActive = false,
  minColumns = 2,
  maxColumns = 5,
  className = "",
}: GridColumnSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  
  // Close on outside click
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    
    if (isOpen) {
      document.addEventListener("mousedown", handleClickOutside);
      return () => document.removeEventListener("mousedown", handleClickOutside);
    }
  }, [isOpen]);
  
  // Close on Escape
  useEffect(() => {
    function handleEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    }
    
    if (isOpen) {
      document.addEventListener("keydown", handleEscape);
      return () => document.removeEventListener("keydown", handleEscape);
    }
  }, [isOpen]);
  
  // Generate column options based on min/max
  const columnOptions = Array.from(
    { length: maxColumns - minColumns + 1 },
    (_, i) => minColumns + i
  );
  
  const handleToggle = () => {
    if (!isOpen && onActivate) {
      // Activating grid view when opening dropdown
      onActivate();
    }
    setIsOpen(!isOpen);
  };
  
  return (
    <div ref={dropdownRef} className={`relative ${className}`}>
      {/* Trigger button - shows current grid */}
      <button
        onClick={handleToggle}
        className={`p-2 rounded transition-all flex items-center gap-1 border ${
          isActive || isOpen
            ? "bg-slate-700/50 border-white/40 text-white"
            : "bg-producer-bg-secondary border-white/20 text-producer-text-muted hover:text-producer-text-primary hover:border-white/30"
        }`}
        title={`Grid: ${value} columns`}
      >
        <GridIcon columns={value} size={18} active={isActive || isOpen} />
      </button>
      
      {/* Dropdown */}
      {isOpen && (
        <div className="absolute top-full right-0 mt-1 p-2 rounded-lg border border-producer-border bg-producer-bg-secondary shadow-lg z-50">
          <div className="flex flex-col gap-1">
            {columnOptions.map((cols) => (
              <button
                key={cols}
                onClick={() => {
                  onChange(cols);
                  if (onActivate) onActivate();
                  setIsOpen(false);
                }}
                className={`p-2 rounded flex items-center justify-center transition-all border ${
                  value === cols
                    ? "bg-slate-700/50 border-white/40 text-white"
                    : "border-white/20 hover:bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary hover:border-white/30"
                }`}
                title={`${cols} columns`}
              >
                <GridIcon columns={cols} size={24} active={value === cols} />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// Utility: Get responsive grid classes based on column count
export function getGridClasses(columns: number): string {
  // Base responsive behavior:
  // - Mobile (<640px): Always 1 column
  // - Tablet (640-1024px): Max 2-3 columns depending on setting
  // - Desktop (>1024px): Use full column setting
  
  switch (columns) {
    case 2:
      return "grid-cols-1 sm:grid-cols-2";
    case 3:
      return "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3";
    case 4:
      return "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4";
    case 5:
      return "grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5";
    default:
      return "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4";
  }
}
