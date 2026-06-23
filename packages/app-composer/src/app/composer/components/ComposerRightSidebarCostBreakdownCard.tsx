type Props = {
  selectedKbId: string | null;
  inputTokens: number;
  outputTokens: number;
  totalCostUsd: number;
  footerLabel: string;
};

export default function ComposerRightSidebarCostBreakdownCard({
  selectedKbId,
  inputTokens,
  outputTokens,
  totalCostUsd,
  footerLabel,
}: Props) {
  if (!selectedKbId) return null;

  return (
    <div className="mb-5">
      <div className="text-10 font-bold uppercase tracking-wider mb-2.5 text-producer-text-muted">
        Cost Breakdown
      </div>
      <div className="border border-producer-border rounded-lg p-4">
        <div className="grid grid-cols-2 gap-2 text-12 pt-3 border-t border-producer-border">
          <span className="text-producer-text-muted">Input (Read KB)</span>
          <span className="font-semibold text-right">{inputTokens.toLocaleString()} tokens</span>

          <span></span>
          <span className="font-semibold text-right text-blue-400">
            ${((inputTokens / 1000) * 0.0008).toFixed(2)}
          </span>

          <span className="text-producer-text-muted">Output (Generate)</span>
          <span className="font-semibold text-right">{outputTokens.toLocaleString()} tokens</span>

          <span></span>
          <span className="font-semibold text-right text-orange-400">
            ${((outputTokens / 1000) * 0.0032).toFixed(2)}
          </span>

          <span className="pt-2 border-t border-producer-border font-semibold text-producer-text-primary">
            Total
          </span>
          <span className="pt-2 border-t border-producer-border font-bold text-16 text-right text-green-400">
            ${totalCostUsd.toFixed(2)}
          </span>
        </div>

        <div className="text-10 text-producer-text-muted mt-3 text-center">{footerLabel}</div>
      </div>
    </div>
  );
}
