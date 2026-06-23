import { ArrowUp, Mic, Plus } from "lucide-react";

type StudioMode = "idle" | "chat" | "generate" | "rewrite";

type Props = {
  studioMode: StudioMode;

  modeDropdownOpen: boolean;
  onToggleModeDropdown: () => void;
  onCloseModeDropdown: () => void;
  onSelectGenerate: () => void;
  onSelectChat: () => void;
  onSelectRewrite: () => void;

  selectedKbId: string | null;
  knowledgeBases: any[];
  onOpenKbSelector: () => void;

  onClickPlus: () => void;

  studioInputHasText: boolean;
  isSubmitting: boolean;
  onSubmit: () => void;
  onVoiceClick: () => void;
};

export default function ComposerStudioBottomToolbar({
  studioMode,
  modeDropdownOpen,
  onToggleModeDropdown,
  onCloseModeDropdown,
  onSelectGenerate,
  onSelectChat,
  onSelectRewrite,
  selectedKbId,
  knowledgeBases,
  onOpenKbSelector,
  onClickPlus,
  studioInputHasText,
  isSubmitting,
  onSubmit,
  onVoiceClick,
}: Props) {
  const plusDisabled = studioMode !== "generate";

  return (
    <div className="flex items-center justify-between px-3 py-1 border-t border-producer-border/30">
      <div className="flex items-center gap-1">
        <button
          onClick={plusDisabled ? undefined : onClickPlus}
          disabled={plusDisabled}
          title={
            plusDisabled
              ? "Coming soon: Upload text, voice audio, or video for auto-transcription"
              : "Add content to Knowledge Base"
          }
          className={`w-9 h-9 rounded-full border border-producer-border/50 flex items-center justify-center transition-colors ${
            plusDisabled ? "opacity-40 cursor-not-allowed" : "hover:bg-producer-hover"
          }`}
        >
          <Plus size={18} className="text-producer-text-muted" />
        </button>

        <ComposerStudioModeDropdown
          studioMode={studioMode}
          isOpen={modeDropdownOpen}
          onToggleOpen={onToggleModeDropdown}
          onClose={onCloseModeDropdown}
          onSelectGenerate={onSelectGenerate}
          onSelectChat={onSelectChat}
          onSelectRewrite={onSelectRewrite}
        />

        <ComposerStudioKbSelectorButton
          studioMode={studioMode}
          selectedKbId={selectedKbId}
          knowledgeBases={knowledgeBases}
          onOpen={onOpenKbSelector}
        />
      </div>

      {studioInputHasText ? (
        <button
          onClick={onSubmit}
          disabled={isSubmitting}
          className={`w-9 h-9 rounded-full flex items-center justify-center ${
            studioMode === "rewrite"
              ? "bg-teal-500 hover:bg-teal-600"
              : studioMode === "chat"
                ? "bg-purple-500 hover:bg-purple-600"
                : "bg-blue-500 hover:bg-blue-600"
          }`}
        >
          {isSubmitting ? (
            <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : (
            <ArrowUp size={18} className="text-white" />
          )}
        </button>
      ) : (
        <button
          onClick={onVoiceClick}
          className="w-9 h-9 rounded-full border border-producer-border/50 hover:bg-producer-hover flex items-center justify-center transition-colors"
        >
          <Mic size={18} className="text-producer-text-muted" />
        </button>
      )}
    </div>
  );
}

import ComposerStudioKbSelectorButton from "./ComposerStudioKbSelectorButton";
import ComposerStudioModeDropdown from "./ComposerStudioModeDropdown";

