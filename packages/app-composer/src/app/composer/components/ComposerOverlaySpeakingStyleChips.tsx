type Props = {
  isRewriteProfile: boolean;
  options: string[];
  selected: string[];
  onToggle: (value: string) => void;
};

export default function ComposerOverlaySpeakingStyleChips({
  isRewriteProfile,
  options,
  selected,
  onToggle,
}: Props) {
  return (
    <div>
      <label className="block text-13 font-semibold text-producer-text-primary mb-3">
        {isRewriteProfile ? "Writing Style" : "Speaking Style"} (Select multiple)
      </label>
      <div className="flex flex-wrap gap-2">
        {options.map((style) => {
          const isSelected = selected.includes(style);
          return (
            <button
              key={style}
              onClick={() => onToggle(style)}
              className={`px-3 py-2 rounded-full text-13 font-medium transition-colors border ${
                isSelected
                  ? isRewriteProfile
                    ? 'bg-teal-500/20 text-teal-300 border-teal-500/50'
                    : 'bg-blue-500/20 text-blue-300 border-blue-500/50'
                  : 'border-producer-border text-producer-text-muted hover:bg-producer-hover'
              }`}
            >
              {style}
            </button>
          );
        })}
      </div>
    </div>
  );
}
