import { ChevronDown } from "lucide-react";

type StudioMode = "idle" | "chat" | "generate" | "rewrite";

type Props = {
  studioMode: StudioMode;
  isOpen: boolean;
  onToggleOpen: () => void;
  onClose: () => void;
  onSelectGenerate: () => void;
  onSelectChat: () => void;
  onSelectRewrite: () => void;
};

export default function ComposerStudioModeDropdown({
  studioMode,
  isOpen,
  onToggleOpen,
  onClose,
  onSelectGenerate,
  onSelectChat,
  onSelectRewrite,
}: Props) {
  const effectiveMode = studioMode === "idle" ? "chat" : studioMode;

  return (
    <div className="relative">
      <button
        onClick={onToggleOpen}
        className="flex items-center gap-1 px-3 py-2 rounded-lg hover:bg-producer-hover text-13 text-producer-text-muted font-medium transition-colors"
      >
        <span>
          {effectiveMode === "chat"
            ? "Explore Ideas"
            : effectiveMode === "generate"
              ? "Compose Content"
              : "Clarify Writing"}
        </span>
        <ChevronDown size={14} />
      </button>

      {isOpen && (
        <>
          <div className="fixed inset-0 z-40" onClick={onClose} />
          <div className="absolute left-0 bottom-full mb-2 w-72 rounded-xl border border-producer-border bg-producer-card shadow-xl z-50 overflow-hidden">
            <button
              onClick={onSelectGenerate}
              className={`w-full px-4 py-3 text-left hover:bg-producer-hover transition-colors ${
                effectiveMode === "generate" ? "bg-producer-hover" : ""
              }`}
            >
              <div className="text-14 font-medium text-producer-text-primary">Compose Content</div>
              <p className="text-12 text-producer-text-muted mt-1">Generate new scripts from your KB</p>
            </button>
            <button
              onClick={onSelectChat}
              className={`w-full px-4 py-3 text-left hover:bg-producer-hover transition-colors border-t border-producer-border/50 ${
                effectiveMode === "chat" ? "bg-producer-hover" : ""
              }`}
            >
              <div className="text-14 font-medium text-producer-text-primary">Explore Ideas</div>
              <p className="text-12 text-producer-text-muted mt-1">Chat and brainstorm with your KB</p>
            </button>
            <button
              onClick={onSelectRewrite}
              className={`w-full px-4 py-3 text-left hover:bg-producer-hover transition-colors border-t border-producer-border/50 ${
                effectiveMode === "rewrite" ? "bg-producer-hover" : ""
              }`}
            >
              <div className="text-14 font-medium text-producer-text-primary">Clarify Writing</div>
              <p className="text-12 text-producer-text-muted mt-1">Clean up and improve any text</p>
            </button>
          </div>
        </>
      )}
    </div>
  );
}
