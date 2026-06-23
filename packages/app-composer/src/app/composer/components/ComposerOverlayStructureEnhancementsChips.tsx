type Props = {
  selectedEnhancements: string[];
  options: string[];
  isRewriteProfile: boolean;
  onToggleEnhancement: (enhancement: string) => void;
};

export default function ComposerOverlayStructureEnhancementsChips({
  selectedEnhancements,
  options,
  isRewriteProfile,
  onToggleEnhancement,
}: Props) {
  return (
    <div>
      <label className="block text-13 font-semibold text-producer-text-primary mb-3">
        Structure & Enhancements
      </label>
      <div className="flex flex-wrap gap-2">
        {options.map((enhancement) => {
          const isSelected = selectedEnhancements.includes(enhancement);
          return (
            <button
              key={enhancement}
              onClick={() => onToggleEnhancement(enhancement)}
              className={`px-3 py-2 rounded-full text-13 font-medium transition-colors border ${
                isSelected
                  ? isRewriteProfile
                    ? 'bg-teal-500/20 text-teal-300 border-teal-500/50'
                    : 'bg-blue-500/20 text-blue-300 border-blue-500/50'
                  : 'border-producer-border text-producer-text-muted hover:bg-producer-hover'
              }`}
            >
              {enhancement}
            </button>
          );
        })}
      </div>
    </div>
  );
}
