import { ChevronDown } from "lucide-react";

type Props = {
  studioMode: "idle" | "chat" | "generate" | "rewrite";
  selectedKbId: string | null;
  knowledgeBases: any[];
  onOpen: () => void;
};

export default function ComposerStudioKbSelectorButton({
  studioMode,
  selectedKbId,
  knowledgeBases,
  onOpen,
}: Props) {
  const isKbMode = studioMode === "chat" || studioMode === "generate";
  if (!isKbMode) return null;

  if (selectedKbId) {
    return (
      <button
        onClick={onOpen}
        className="flex items-center gap-1 px-3 py-2 rounded-lg hover:bg-producer-hover text-13 text-producer-text-muted transition-colors"
      >
        <span>
          {knowledgeBases.find((kb: any) => kb.id === selectedKbId)?.display_name || "KB"}
        </span>
        <ChevronDown size={14} />
      </button>
    );
  }

  return (
    <button
      onClick={onOpen}
      className="flex items-center gap-1 px-3 py-2 rounded-lg border border-dashed border-producer-border/50 hover:bg-producer-hover hover:border-transparent text-13 text-producer-text-muted transition-colors"
    >
      <span>Select KB</span>
      <ChevronDown size={14} />
    </button>
  );
}
