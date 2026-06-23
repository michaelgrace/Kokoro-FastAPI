type Props = {
  valueMinutes: number;
  minMinutes?: number;
  maxMinutes?: number;
  onChangeMinutes: (minutes: number) => void;
};

export default function ComposerRightSidebarScriptDurationSlider({
  valueMinutes,
  minMinutes = 1,
  maxMinutes = 15,
  onChangeMinutes,
}: Props) {
  const range = Math.max(1, maxMinutes - minMinutes);
  const percent = ((valueMinutes - minMinutes) / range) * 100;

  return (
    <div className="mb-3">
      <div className="flex justify-between items-center mb-3">
        <span className="text-11 text-producer-text-muted uppercase tracking-wide">
          Script Length
        </span>
        <span className="text-16 font-bold text-blue-400" suppressHydrationWarning>
          {valueMinutes} min
        </span>
      </div>
      <input
        type="range"
        min={minMinutes}
        max={maxMinutes}
        value={valueMinutes}
        step={1}
        onChange={(e) => onChangeMinutes(parseInt(e.target.value))}
        className="w-full h-1.5 bg-producer-border rounded appearance-none cursor-pointer slider-thumb"
        style={{
          background: `linear-gradient(to right, rgb(59, 130, 246) 0%, rgb(59, 130, 246) ${percent}%, rgb(42, 42, 42) ${percent}%, rgb(42, 42, 42) 100%)`,
        }}
      />
      <div className="flex justify-between text-10 text-producer-text-muted mt-1">
        <span>{minMinutes} min</span>
        <span>{maxMinutes} min</span>
      </div>
    </div>
  );
}
