type Props = {
  options: string[];
  selected: string[];
  onToggle: (value: string) => void;
};

export default function ComposerOverlayContentFrameworksChips({
  options,
  selected,
  onToggle,
}: Props) {
  return (
    <div>
      <label className="block text-13 font-semibold text-producer-text-primary mb-3">
        Content Frameworks (Select multiple)
      </label>
      <div className="flex flex-wrap gap-2">
        {options.map((framework) => {
          const isSelected = selected.includes(framework);
          return (
            <button
              key={framework}
              onClick={() => onToggle(framework)}
              className={`px-3 py-2 rounded-full text-13 font-medium transition-colors border ${
                isSelected
                  ? 'bg-blue-500/20 text-blue-300 border-blue-500/50'
                  : 'border-producer-border text-producer-text-muted hover:bg-producer-hover'
              }`}
            >
              {framework}
            </button>
          );
        })}
      </div>
    </div>
  );
}
