type Props = {
  valueMinutes: number;
  onChangeMinutes: (minutes: number) => void;
  minMinutes?: number;
  maxMinutes?: number;
  resetMinutes?: number;
  stepMinutes?: number;
};

export default function ComposerOverlayContentLengthSlider({
  valueMinutes,
  onChangeMinutes,
  minMinutes = 1,
  maxMinutes = 15,
  resetMinutes = 7,
  stepMinutes = 3,
}: Props) {
  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <label className="text-13 font-semibold text-producer-text-primary">
          Content Length: <span className="text-blue-400">{valueMinutes} min</span>
        </label>
        <div className="flex gap-1">
          <button
            onClick={() => onChangeMinutes(Math.max(minMinutes, valueMinutes - stepMinutes))}
            className="px-2.5 py-1 rounded-full text-11 font-medium border border-producer-border text-producer-text-muted hover:bg-producer-hover transition-colors"
          >
            -{stepMinutes}
          </button>
          <button
            onClick={() => onChangeMinutes(resetMinutes)}
            className="px-2.5 py-1 rounded-full text-11 font-medium border border-producer-border text-producer-text-muted hover:bg-producer-hover transition-colors"
          >
            Reset
          </button>
          <button
            onClick={() => onChangeMinutes(Math.min(maxMinutes, valueMinutes + stepMinutes))}
            className="px-2.5 py-1 rounded-full text-11 font-medium border border-producer-border text-producer-text-muted hover:bg-producer-hover transition-colors"
          >
            +{stepMinutes}
          </button>
        </div>
      </div>
      <input
        type="range"
        min={minMinutes}
        max={maxMinutes}
        value={valueMinutes}
        onChange={(e) => onChangeMinutes(parseInt(e.target.value))}
        className="w-full h-2 bg-producer-bg-tertiary rounded-lg appearance-none cursor-pointer accent-blue-600"
      />
      <div className="flex justify-between text-11 text-producer-text-muted mt-1">
        <span>{minMinutes} min</span>
        <span>{maxMinutes} min</span>
      </div>
    </div>
  );
}
