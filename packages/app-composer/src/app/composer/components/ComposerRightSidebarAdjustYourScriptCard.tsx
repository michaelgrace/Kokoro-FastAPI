import ComposerRightSidebarOutputEstimateCard from "./ComposerRightSidebarOutputEstimateCard";
import ComposerRightSidebarScriptDurationSlider from "./ComposerRightSidebarScriptDurationSlider";

type Props = {
  scriptDurationMinutes: number;
  onChangeScriptDurationMinutes: (minutes: number) => void;
};

export default function ComposerRightSidebarAdjustYourScriptCard({
  scriptDurationMinutes,
  onChangeScriptDurationMinutes,
}: Props) {
  return (
    <div className="mb-5">
      <div className="text-10 font-bold uppercase tracking-wider mb-2.5 text-producer-text-muted">
        Adjust Your Script
      </div>
      <div className="border border-producer-border rounded-lg p-4">
        <ComposerRightSidebarScriptDurationSlider
          valueMinutes={scriptDurationMinutes}
          minMinutes={1}
          maxMinutes={15}
          onChangeMinutes={onChangeScriptDurationMinutes}
        />

        <ComposerRightSidebarOutputEstimateCard
          scriptDurationMinutes={scriptDurationMinutes}
        />
      </div>
    </div>
  );
}
