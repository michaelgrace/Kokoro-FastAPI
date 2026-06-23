type LengthOption = "Shorter" | "Same" | "Longer";

type Props = {
  value: LengthOption;
  onChange: (value: LengthOption) => void;
};

export default function ComposerOverlayOutputLengthChips({ value, onChange }: Props) {
  return (
    <div>
      <label className="block text-13 font-semibold text-producer-text-primary mb-3">
        Output Length (relative to input)
      </label>
      <div className="flex flex-wrap gap-2">
        {(["Shorter", "Same", "Longer"] as const).map((option) => {
          const isSelected = value === option;
          return (
            <button
              key={option}
              onClick={() => onChange(option)}
              className={`px-4 py-2 rounded-full text-13 font-medium transition-colors border ${
                isSelected
                  ? 'bg-teal-500/20 text-teal-300 border-teal-500/50'
                  : 'border-producer-border text-producer-text-muted hover:bg-producer-hover'
              }`}
            >
              {option}
            </button>
          );
        })}
      </div>
      <p className="text-11 text-producer-text-muted mt-2">
        {value === "Shorter"
          ? "Condense and tighten - remove redundancy, be more concise"
          : value === "Longer"
            ? "Expand with more detail, examples, and explanations"
            : "Maintain similar length while improving structure and clarity"}
      </p>
    </div>
  );
}
