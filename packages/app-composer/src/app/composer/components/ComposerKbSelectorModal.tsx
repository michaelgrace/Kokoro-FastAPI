import { Check, Database, X } from "lucide-react";

type Props = {
  isOpen: boolean;
  knowledgeBases: any[];
  selectedKbId: string | null;
  studioMode: "idle" | "chat" | "generate" | "rewrite";
  onClose: () => void;
  onSelectKbId: (kbId: string) => void;
};

export default function ComposerKbSelectorModal({
  isOpen,
  knowledgeBases,
  selectedKbId,
  studioMode,
  onClose,
  onSelectKbId,
}: Props) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative w-full max-w-md mx-4 rounded-xl border border-producer-border bg-producer-card shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between px-5 py-4 border-b border-producer-border">
          <h3 className="text-16 font-semibold text-producer-text-primary">Select Knowledge Base</h3>
          <button
            onClick={onClose}
            className="p-1 rounded-lg hover:bg-producer-hover transition-colors"
          >
            <X size={18} className="text-producer-text-muted" />
          </button>
        </div>

        <div className="max-h-80 overflow-y-auto">
          {knowledgeBases.length === 0 ? (
            <div className="px-5 py-8 text-center text-producer-text-muted">
              <Database size={32} className="mx-auto mb-3 opacity-50" />
              <p className="text-14">No Knowledge Bases found</p>
              <p className="text-12 mt-1">Create one to get started</p>
            </div>
          ) : (
            knowledgeBases.map((kb: any) => (
              <button
                key={kb.id}
                onClick={() => onSelectKbId(kb.id)}
                className={`w-full px-5 py-3 text-left hover:bg-producer-hover transition-colors border-b border-producer-border/50 last:border-b-0 ${
                  selectedKbId === kb.id ? 'bg-producer-hover' : ''
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div
                      className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                        selectedKbId === kb.id ? 'bg-blue-500/20' : 'bg-producer-bg-tertiary'
                      }`}
                    >
                      <Database
                        size={16}
                        className={
                          selectedKbId === kb.id
                            ? 'text-blue-400'
                            : 'text-producer-text-muted'
                        }
                      />
                    </div>
                    <div>
                      <p className="text-14 font-medium text-producer-text-primary">
                        {kb.display_name || kb.name}
                      </p>
                      <p className="text-12 text-producer-text-muted">{kb.total_videos || 0} items</p>
                    </div>
                  </div>
                  {selectedKbId === kb.id && <Check size={18} className="text-blue-400" />}
                </div>
              </button>
            ))
          )}
        </div>

        <div className="px-5 py-3 border-t border-producer-border bg-producer-bg-secondary">
          <p className="text-11 text-producer-text-muted text-center">
            {studioMode === "chat"
              ? "Chat and explore ideas from this knowledge base"
              : "Generate content using this knowledge base"}
          </p>
        </div>
      </div>
    </div>
  );
}
