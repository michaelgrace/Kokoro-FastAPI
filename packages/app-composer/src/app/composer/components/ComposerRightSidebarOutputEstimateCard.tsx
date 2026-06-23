type Props = {
  scriptDurationMinutes: number;
};

export default function ComposerRightSidebarOutputEstimateCard({
  scriptDurationMinutes,
}: Props) {
  return (
    <div className="rounded-md p-3 mt-3">
      <div className="flex justify-between mb-2">
        <span className="text-11 text-producer-text-muted uppercase tracking-wide">
          Output Estimate
        </span>
      </div>
      <div className="grid grid-cols-3 gap-3 text-center">
        <div>
          <div className="text-18 font-bold text-purple-400" suppressHydrationWarning>
            ~{Math.round(scriptDurationMinutes * 150).toLocaleString()}
          </div>
          <div className="text-11 text-producer-text-muted uppercase tracking-wide">Words</div>
        </div>
        <div>
          <div className="text-18 font-bold text-blue-400" suppressHydrationWarning>
            ~{Math.round(scriptDurationMinutes * 750).toLocaleString()}
          </div>
          <div className="text-11 text-producer-text-muted uppercase tracking-wide">Chars</div>
        </div>
        <div>
          <div className="text-18 font-bold text-orange-400" suppressHydrationWarning>
            {Math.round(scriptDurationMinutes * 200).toLocaleString()}
          </div>
          <div className="text-11 text-producer-text-muted uppercase tracking-wide">Tokens</div>
        </div>
      </div>
    </div>
  );
}
