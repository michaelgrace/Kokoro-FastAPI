
type KnowledgeBaseLike = {
  id: string;
  name?: string;
};

type Props = {
  selectedKbId: string | null;
  knowledgeBases: KnowledgeBaseLike[];
  videoCount: number;
  totalMinutes: number;
};

export default function ComposerRightSidebarKnowledgeBaseCard({
  selectedKbId,
  knowledgeBases,
  videoCount,
  totalMinutes,
}: Props) {
  if (!selectedKbId) return null;

  const kbName =
    knowledgeBases.find((kb) => kb.id === selectedKbId)?.name || "Selected KB";

  return (
    <div className="mb-5">
      <div className="text-10 font-bold uppercase tracking-wider mb-2.5 text-producer-text-muted">
        Knowledge Base
      </div>
      <div className="bg-producer-card border border-producer-border rounded-lg p-3">
        <div className="text-13 font-semibold mb-2 text-producer-text-primary">{kbName}</div>
        <div className="flex gap-3">
          <span className="px-2.5 py-1 bg-blue-500/15 border border-blue-500/30 text-blue-400 rounded-xl text-10 font-semibold uppercase tracking-wide">
            {videoCount} items
          </span>
          <span className="px-2.5 py-1 bg-orange-500/15 border border-orange-500/30 text-orange-400 rounded-xl text-10 font-semibold uppercase tracking-wide">
            {totalMinutes} min
          </span>
        </div>
      </div>
    </div>
  );
}
