import { ArrowUp, BookText, Copy, Eye, Mic, Plus, Save, Settings, ThumbsDown, ThumbsUp } from "lucide-react";

import { COMPOSER_API_KEYS } from "../composer-boundary";
import ComposerStudioBottomToolbar from "./ComposerStudioBottomToolbar";
import ComposerStudioKbSelectorButton from "./ComposerStudioKbSelectorButton";
import ComposerStudioModeDropdown from "./ComposerStudioModeDropdown";

type StudioMode = "idle" | "chat" | "generate" | "rewrite";

type Props = {
  studioMode: StudioMode;
  setStudioMode: (mode: StudioMode) => void;

  simpleView: boolean;

  clarifyMessages: any[];
  chatMessages: any[];
  generateMessages: any[];



  studioInput: string;
  setStudioInput: (value: string) => void;

  studioIsSubmitting: boolean;
  isGenerating: boolean;

  modeDropdownOpen: boolean;
  setModeDropdownOpen: (open: boolean) => void;

  dropdownKbId: string | null;
  knowledgeBases: any[];

  studioTextareaRef: any;
  studioChatScrollRef: any;

  autoResizeTextarea: (el: HTMLTextAreaElement) => void;

  setKbSelectorOpen: (open: boolean) => void;
  setSettingsOverlayOpen: (open: boolean) => void;

  handleStudioSubmit: () => void;
  handleClearStudioChat: () => void;
  handleExecuteGeneration: (prompt: string, originalQuery: string) => void;
  handleCopyChatAnswer: (answer: string) => void;

  setPreviousView: (view: any) => void;
  setCurrentView: (view: any) => void;
  setSelectedScriptId: (id: string | null) => void;

  mutateContentList: (key: string) => Promise<any>;

  toast: any;

  writingAssistModelsData: any;
  llmModelsData: any;
  kbGenerationSettings: any;
  rewriterSettings: any;
};

export default function ComposerStudioView({
  studioMode,
  setStudioMode,
  simpleView,
  clarifyMessages,
  chatMessages,
  generateMessages,

  studioInput,
  setStudioInput,
  studioIsSubmitting,
  isGenerating,
  modeDropdownOpen,
  setModeDropdownOpen,
  dropdownKbId,
  knowledgeBases,
  studioTextareaRef,
  studioChatScrollRef,
  autoResizeTextarea,
  setKbSelectorOpen,
  setSettingsOverlayOpen,
  handleStudioSubmit,
  handleClearStudioChat,
  handleExecuteGeneration,
  handleCopyChatAnswer,
  setPreviousView,
  setCurrentView,
  setSelectedScriptId,
  mutateContentList,
  toast,
  writingAssistModelsData,
  llmModelsData,
  kbGenerationSettings,
  rewriterSettings,
}: Props) {
  const hasMessages =
    (studioMode === "rewrite" && clarifyMessages.length > 0) ||
    (studioMode === "generate" && generateMessages.length > 0) ||
    (studioMode === "chat" && chatMessages.length > 0);

  const getLatestAssistantText = (): string | null => {
    if (studioMode === "chat") {
      for (let i = chatMessages.length - 1; i >= 0; i--) {
        const msg = chatMessages[i];
        if (msg?.role !== "assistant") continue;
        if (typeof msg?.streamedContent === "string" && msg.streamedContent.trim()) {
          return msg.streamedContent;
        }
        if (typeof msg?.content === "string" && msg.content.trim()) {
          return msg.content;
        }
      }
      return null;
    }

    if (studioMode === "rewrite") {
      for (let i = clarifyMessages.length - 1; i >= 0; i--) {
        const msg = clarifyMessages[i];
        if (msg?.role !== "assistant") continue;
        if (typeof msg?.content === "string" && msg.content.trim()) {
          return msg.content;
        }
      }
      return null;
    }

    if (studioMode === "generate") {
      for (let i = generateMessages.length - 1; i >= 0; i--) {
        const msg = generateMessages[i];
        if (!msg) continue;
        if (typeof msg?.streamedContent === "string" && msg.streamedContent.trim()) {
          return msg.streamedContent;
        }
        if (typeof msg?.content === "string" && msg.content.trim()) {
          return msg.content;
        }
      }
      return null;
    }

    return null;
  };

  const handleCopyLatestAnswer = () => {
    const latest = getLatestAssistantText();
    if (!latest) {
      toast("Nothing to copy yet", { icon: <Copy size={16} /> });
      return;
    }
    handleCopyChatAnswer(latest);
  };

  return hasMessages ? (
    /* ===== ACTIVE STATE: Chat above, input fixed at bottom ===== */
    <div className="flex flex-col h-[calc(100vh-120px)]">
      {/* Chat Messages Area - scrollable with ref for auto-scroll */}
      <div ref={studioChatScrollRef} className="flex-1 overflow-y-auto px-4">
        {studioMode === "rewrite" && clarifyMessages.length > 0 && (
          /* Clarify Writing Chat - Continuous flow like Copilot */
          <div className="max-w-3xl mx-auto py-6">
            {clarifyMessages.map((msg, index) => (
              <div
                key={msg.id}
                className={index > 0 ? "mt-6 pt-6 border-t border-producer-border/30" : ""}
              >
                {/* User Input - compact, right-aligned feel */}
                {msg.role === "user" && (
                  <div className="mb-4">
                    <div className="text-11 font-medium text-producer-text-muted mb-2 uppercase tracking-wide">
                      Your Input
                    </div>
                    <div className="bg-producer-bg-tertiary/50 border border-producer-border/50 rounded-lg p-3 text-14 text-producer-text-secondary whitespace-pre-wrap max-h-[120px] overflow-y-auto">
                      {msg.content}
                    </div>
                  </div>
                )}

                {/* Assistant Response - prominent, flows naturally */}
                {msg.role === "assistant" && (
                  <div>
                    {msg.isStreaming ? (
                      /* Streaming state */
                      <div className="text-[15px] text-producer-text-primary whitespace-pre-wrap leading-[1.7]">
                        {msg.streamedContent || (
                          <span className="text-producer-text-muted">Processing...</span>
                        )}
                        <span className="inline-block w-2 h-5 bg-teal-500 ml-1 animate-pulse align-middle" />
                      </div>
                    ) : (
                      /* Complete state - clean, readable */
                      <div>
                        <div className="text-[15px] text-producer-text-primary whitespace-pre-wrap leading-[1.7]">
                          {msg.content}
                        </div>

                        {/* Inline actions - subtle, below content */}
                        <div className="flex items-center gap-4 mt-4 pt-3 border-t border-producer-border/20">
                          <span className="text-11 text-producer-text-muted">
                            {msg.wordCount} words {msg.llmUsed && `· ${msg.llmUsed}`} {msg.costUsd !== undefined && `· $${msg.costUsd.toFixed(4)}`}
                          </span>
                          <div className="flex items-center gap-1 ml-auto">
                            <button
                              onClick={() => {
                                navigator.clipboard.writeText(msg.content);
                                toast.success("Copied");
                              }}
                              className="p-1.5 rounded hover:bg-producer-hover text-producer-text-muted hover:text-producer-text-primary transition-colors"
                              title="Copy"
                            >
                              <Copy size={14} />
                            </button>
                            <button
                              onClick={() => {
                                toast.success("Saved to Generated Scripts");
                                setCurrentView("generated-scripts");
                              }}
                              className="p-1.5 rounded hover:bg-producer-hover text-producer-text-muted hover:text-producer-text-primary transition-colors"
                              title="Save"
                            >
                              <Save size={14} />
                            </button>
                          </div>
                        </div>

                        {/* Quick refinements - only show for last assistant message */}
                        {index === clarifyMessages.length - 1 && (
                          <div className="flex flex-wrap gap-2 mt-3">
                            {["Shorter", "More casual", "Add hook", "Bullet points"].map((chip) => (
                              <button
                                key={chip}
                                onClick={() => {
                                  setStudioInput(`${chip}: `);
                                  studioTextareaRef.current?.focus();
                                }}
                                className="px-2.5 py-1 rounded-full text-11 border border-producer-border/50 text-producer-text-muted hover:border-teal-500/50 hover:text-teal-400 transition-colors"
                              >
                                {chip}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Explore Ideas Chat - Chat-style Q&A with KB */}
        {studioMode === "chat" && chatMessages.length > 0 && (
          <div className="max-w-3xl mx-auto py-6">
            {chatMessages.map((msg, index) => (
              <div
                key={msg.id}
                className={index > 0 ? "mt-6 pt-6 border-t border-producer-border/30" : ""}
              >
                {/* User Question */}
                {msg.role === "user" && (
                  <div className="mb-4">
                    <div className="text-11 font-medium text-producer-text-muted mb-2 uppercase tracking-wide">
                      Your Question
                    </div>
                    <div className="bg-producer-bg-tertiary/50 border border-producer-border/50 rounded-lg p-3 text-14 text-producer-text-secondary whitespace-pre-wrap">
                      {msg.content}
                    </div>
                  </div>
                )}

                {/* Assistant Response */}
                {msg.role === "assistant" && (
                  <div>
                    {msg.isStreaming ? (
                      /* Streaming state */
                      <div className="text-[15px] text-producer-text-primary whitespace-pre-wrap leading-[1.7]">
                        {msg.streamedContent ? (
                          <>
                            {msg.streamedContent}
                            <span className="inline-block w-2 h-5 bg-producer-accent ml-1 animate-pulse rounded-sm align-middle" />
                          </>
                        ) : (
                          <span className="inline-flex items-center gap-3 text-producer-text-muted">
                            <span className="flex gap-1.5" aria-hidden="true">
                              <span className="w-2.5 h-2.5 bg-cyan-500 rounded-full animate-bounce"></span>
                              <span className="w-2.5 h-2.5 bg-cyan-500 rounded-full animate-bounce [animation-delay:150ms]"></span>
                              <span className="w-2.5 h-2.5 bg-cyan-500 rounded-full animate-bounce [animation-delay:300ms]"></span>
                            </span>
                            <span>Exploring your knowledge base...</span>
                          </span>
                        )}
                      </div>
                    ) : (
                      /* Complete state */
                      <div>
                        <div className="text-[15px] text-producer-text-primary whitespace-pre-wrap leading-[1.7]">
                          {msg.content}
                        </div>

                        {/* Metadata footer */}
                        <div className="flex items-center gap-4 mt-4 pt-3 border-t border-producer-border/20">
                          <span className="text-11 text-producer-text-muted">
                            {msg.sources_count} sources {msg.cost_usd !== undefined && `· $${msg.cost_usd.toFixed(4)}`}
                          </span>
                          <div className="flex items-center gap-2 ml-auto">
                            <button
                              onClick={() => handleCopyChatAnswer(msg.content)}
                              className="flex items-center gap-1 px-2 py-1 rounded text-11 text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover transition-colors"
                              title="Copy answer to clipboard"
                            >
                              <Copy size={14} />
                              <span>Copy</span>
                            </button>
                          </div>
                        </div>

                        {/* Follow-up suggestions - only for last message */}
                        {index === chatMessages.length - 1 && (
                          <div className="flex flex-wrap gap-2 mt-3">
                            {[
                              "Tell me more",
                              "Give examples",
                              "How would I use this?",
                              "What else?",
                            ].map((chip) => (
                              <button
                                key={chip}
                                onClick={() => {
                                  setStudioInput(`${chip}`);
                                  studioTextareaRef.current?.focus();
                                }}
                                className="px-2.5 py-1 rounded-full text-11 border border-producer-border/50 text-producer-text-muted hover:border-purple-500/50 hover:text-purple-400 transition-colors"
                              >
                                {chip}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Compose Content (Generate) - Copilot-style borderless like Explore Ideas */}
        {studioMode === "generate" && generateMessages.length > 0 && (
          <div className="max-w-3xl mx-auto py-6">
            {generateMessages.map((message, index) => (
              <div key={message.id} className={index > 0 ? "mt-8" : ""}>
                {/* User Request - subtle like Explore Ideas question */}
                {message.type === "user_request" && (
                  <div className="mb-6">
                    <div className="text-11 font-medium text-producer-text-muted mb-2">Your Request</div>
                    <div className="text-[15px] leading-[1.7] text-producer-text-primary">
                      {message.content}
                    </div>
                  </div>
                )}

                {/* Refine Offer - Shows refined prompt when usePromptHelper is OFF */}
                {message.type === "refine_offer" && (
                  <div className="mb-6">
                    <div className="text-11 font-medium text-purple-400 mb-2">AI Refined Prompt</div>
                    <div className="text-[15px] leading-[1.7] text-producer-text-primary mb-4 whitespace-pre-wrap">
                      {message.content}
                    </div>
                    <div className="flex gap-2 flex-wrap">
                      <button
                        onClick={() => {
                          const originalQuery = message.metadata?.original_query || "";
                          handleExecuteGeneration(message.content, originalQuery);
                        }}
                        disabled={isGenerating}
                        className="px-4 py-2 rounded-full bg-producer-accent hover:bg-producer-accent/90 text-white text-12 font-medium transition-colors disabled:opacity-50"
                      >
                        Use This & Generate
                      </button>
                      <button
                        onClick={() => {
                          setStudioInput(message.content);
                          studioTextareaRef.current?.focus();
                        }}
                        className="px-4 py-2 rounded-full border border-producer-border/50 hover:border-producer-border hover:bg-producer-hover/50 text-producer-text-primary text-12 font-medium transition-colors"
                      >
                        Edit Prompt
                      </button>
                      <button
                        onClick={() => {
                          const originalQuery = message.metadata?.original_query || "";
                          handleExecuteGeneration(originalQuery, originalQuery);
                        }}
                        disabled={isGenerating}
                        className="px-4 py-2 rounded-full border border-producer-border/50 hover:border-producer-border hover:bg-producer-hover/50 text-producer-text-muted text-12 font-medium transition-colors disabled:opacity-50"
                      >
                        Skip Refinement
                      </button>
                    </div>
                  </div>
                )}

                {/* Generating - inline streaming like Explore Ideas */}
                {message.type === "generating" && (
                  <div className="mb-6">
                    {message.isStreaming && message.streamedContent ? (
                      <div className="text-[15px] leading-[1.7] text-producer-text-primary whitespace-pre-wrap">
                        {message.streamedContent}
                        <span className="inline-block w-2 h-5 bg-producer-accent ml-1 animate-pulse rounded-sm" />
                      </div>
                    ) : (
                      <div className="flex items-center gap-3">
                        <div className="flex gap-1.5">
                          <span className="w-2.5 h-2.5 bg-cyan-500 rounded-full animate-bounce"></span>
                          <span className="w-2.5 h-2.5 bg-cyan-500 rounded-full animate-bounce [animation-delay:150ms]"></span>
                          <span className="w-2.5 h-2.5 bg-cyan-500 rounded-full animate-bounce [animation-delay:300ms]"></span>
                        </div>
                        <span className="text-14 text-producer-text-secondary">{message.content}</span>
                      </div>
                    )}
                  </div>
                )}

                {/* Completed - Clean borderless content like Copilot */}
                {message.type === "completed" && (
                  <div className="mb-6">
                    <div className="text-[15px] leading-[1.7] text-producer-text-primary whitespace-pre-wrap">
                      {message.content}
                    </div>

                    <div className="flex items-center justify-between mt-6 pt-4 border-t border-producer-border/30">
                      <div className="flex items-center gap-4 text-11 text-producer-text-muted">
                        {message.metadata?.word_count && <span>{message.metadata.word_count} words</span>}
                        {message.metadata?.sources_count !== undefined && (
                          <span>{message.metadata.sources_count} sources</span>
                        )}
                        {message.metadata?.cost_usd !== undefined && (
                          <span>${message.metadata.cost_usd.toFixed(4)}</span>
                        )}
                        {message.metadata?.llm_used && <span>{message.metadata.llm_used}</span>}
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => {
                            navigator.clipboard.writeText(message.content);
                            toast.success("Copied to clipboard!");
                          }}
                          className="p-2 rounded-lg hover:bg-producer-hover text-producer-text-muted hover:text-producer-text-primary transition-colors"
                          title="Copy to clipboard"
                        >
                          <Copy size={16} />
                        </button>
                        {message.metadata?.script_id && (
                          <button
                            onClick={async () => {
                              await mutateContentList(COMPOSER_API_KEYS.contentList);
                              setSelectedScriptId(message.metadata?.script_id || null);
                              setCurrentView("script-detail");
                            }}
                            className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-producer-accent hover:bg-producer-accent/90 text-white text-11 font-medium transition-colors"
                          >
                            <Eye size={12} />
                            View Script
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Fixed Input Area at Bottom */}
      <div className="flex-shrink-0 px-4 pb-4 pt-2 bg-producer-bg-primary">
        <div className="max-w-3xl mx-auto flex items-center justify-between mb-2 px-2">
          <div className="flex items-center gap-1">
            <button
              type="button"
              className="p-1.5 rounded-md text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover transition-colors"
              aria-label="Thumbs up"
              title="Thumbs up"
            >
              <ThumbsUp size={16} />
            </button>
            <button
              type="button"
              className="p-1.5 rounded-md text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover transition-colors"
              aria-label="Thumbs down"
              title="Thumbs down"
            >
              <ThumbsDown size={16} />
            </button>
            <button
              type="button"
              onClick={handleCopyLatestAnswer}
              className="p-1.5 rounded-md text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover transition-colors"
              aria-label="Copy"
              title="Copy"
            >
              <Copy size={16} />
            </button>
          </div>

          <button
            onClick={handleClearStudioChat}
            className="text-12 text-producer-text-muted hover:text-producer-text-primary transition-colors px-2"
          >
            + New chat
          </button>
        </div>

        <div className="max-w-3xl mx-auto">
          <div className="rounded-3xl border bg-producer-card transition-all duration-200 border-gray-300 dark:border-white/20 shadow-[0_0_15px_rgba(128,128,128,0.1),0_0_30px_rgba(128,128,128,0.05)]">
            <textarea
              ref={studioTextareaRef}
              value={studioInput}
              onChange={(e) => {
                setStudioInput(e.target.value);
                autoResizeTextarea(e.target);
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleStudioSubmit();
                }
              }}
              disabled={studioIsSubmitting}
              placeholder={
                studioMode === "rewrite"
                  ? "Paste more content or ask for changes..."
                  : studioMode === "generate"
                    ? "Describe the content you want to generate..."
                    : "Ask a follow-up question..."
              }
              className="studio-textarea w-full h-[68px] min-h-[68px] max-h-[68px] px-5 py-4 rounded-t-3xl bg-transparent text-producer-text-primary text-[15px] leading-snug placeholder-producer-text-muted focus:outline-none resize-none overflow-y-auto disabled:opacity-50"
            />

            <ComposerStudioBottomToolbar
              studioMode={studioMode}
              modeDropdownOpen={modeDropdownOpen}
              onToggleModeDropdown={() => setModeDropdownOpen(!modeDropdownOpen)}
              onCloseModeDropdown={() => setModeDropdownOpen(false)}
              onSelectGenerate={() => {
                setStudioMode("generate");
                setModeDropdownOpen(false);
                if (!dropdownKbId) {
                  toast("Select a Knowledge Base to compose content", {
                    icon: <BookText size={16} />,
                  });
                  setKbSelectorOpen(true);
                } else {
                  studioTextareaRef.current?.focus();
                }
              }}
              onSelectChat={() => {
                setStudioMode("chat");
                setModeDropdownOpen(false);
                if (!dropdownKbId) {
                  toast("Select a Knowledge Base to explore ideas", {
                    icon: <BookText size={16} />,
                  });
                  setKbSelectorOpen(true);
                } else {
                  studioTextareaRef.current?.focus();
                }
              }}
              onSelectRewrite={() => {
                setStudioMode("rewrite");
                setModeDropdownOpen(false);
                studioTextareaRef.current?.focus();
              }}
              selectedKbId={dropdownKbId}
              knowledgeBases={knowledgeBases}
              onOpenKbSelector={() => setKbSelectorOpen(true)}
              onClickPlus={() => {
                setPreviousView("studio");
                setCurrentView("kb-upload");
              }}
              studioInputHasText={!!studioInput.trim()}
              isSubmitting={studioIsSubmitting}
              onSubmit={handleStudioSubmit}
              onVoiceClick={() => toast("Voice input coming soon!")}
            />
          </div>
        </div>
      </div>
    </div>
  ) : (
    /* ===== INITIAL STATE: Everything centered at 50% vertical ===== */
    <div className="flex flex-col items-center justify-center h-[calc(100vh-120px)]">
      <h1 className="text-[28px] font-semibold text-producer-text-primary mb-8 text-center px-4">
        Nice to see you. What do you want to create?
      </h1>

      <div className="w-full max-w-3xl px-4">
        <div className="rounded-3xl border bg-producer-card transition-all duration-200 border-gray-300 dark:border-white/20 shadow-[0_0_15px_rgba(128,128,128,0.1),0_0_30px_rgba(128,128,128,0.05)]">
          <textarea
            ref={studioTextareaRef}
            value={studioInput}
            onChange={(e) => {
              setStudioInput(e.target.value);
              autoResizeTextarea(e.target);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleStudioSubmit();
              }
            }}
            disabled={studioIsSubmitting}
            placeholder={
              studioMode === "rewrite"
                ? "Paste your raw thoughts, journal entry, or voice transcript here... I'll clean up your notes, organize your thoughts, and fix grammar issues while keeping your authentic voice."
                : studioMode === "generate"
                  ? "Describe the content you want to generate from your Knowledge Base..."
                  : studioMode === "chat"
                    ? "Ask a question about your Knowledge Base..."
                    : "Describe what you want to create..."
            }
            className="studio-textarea w-full h-[68px] min-h-[68px] max-h-[68px] px-5 py-4 rounded-t-3xl bg-transparent text-producer-text-primary text-[15px] leading-snug placeholder-producer-text-muted focus:outline-none resize-none overflow-y-auto disabled:opacity-50"
          />

          {/* Bottom toolbar - unified */}
          {/* OBSOLETE(COMPOSER_STUDIO_TOOLBAR_V1): inline toolbar JSX (plus/mode/kb/send/mic). */}
          {false && (
            <div className="flex items-center justify-between px-3 py-1 border-t border-producer-border/30">
              <div className="flex items-center gap-1">
                <button
                  onClick={() =>
                    studioMode === "generate"
                      ? (() => {
                          setPreviousView("studio");
                          setCurrentView("kb-upload");
                        })()
                      : undefined
                  }
                  disabled={studioMode !== "generate"}
                  title={
                    studioMode !== "generate"
                      ? "Coming soon: Upload text, voice audio, or video for auto-transcription"
                      : "Add content to Knowledge Base"
                  }
                  className={`w-9 h-9 rounded-full border border-producer-border/50 flex items-center justify-center transition-colors ${
                    studioMode !== "generate" ? "opacity-40 cursor-not-allowed" : "hover:bg-producer-hover"
                  }`}
                >
                  <Plus size={18} className="text-producer-text-muted" />
                </button>

                <ComposerStudioModeDropdown
                  studioMode={studioMode as any}
                  isOpen={modeDropdownOpen}
                  onToggleOpen={() => setModeDropdownOpen(!modeDropdownOpen)}
                  onClose={() => setModeDropdownOpen(false)}
                  onSelectGenerate={() => {
                    setStudioMode("generate");
                    setModeDropdownOpen(false);
                    if (!dropdownKbId) {
                      toast("Select a Knowledge Base to compose content", {
                        icon: <BookText size={16} />,
                      });
                      setKbSelectorOpen(true);
                    } else {
                      studioTextareaRef.current?.focus();
                    }
                  }}
                  onSelectChat={() => {
                    setStudioMode("chat");
                    setModeDropdownOpen(false);
                    if (!dropdownKbId) {
                      toast("Select a Knowledge Base to explore ideas", {
                        icon: <BookText size={16} />,
                      });
                      setKbSelectorOpen(true);
                    } else {
                      studioTextareaRef.current?.focus();
                    }
                  }}
                  onSelectRewrite={() => {
                    setStudioMode("rewrite");
                    setModeDropdownOpen(false);
                    studioTextareaRef.current?.focus();
                  }}
                />

                <ComposerStudioKbSelectorButton
                  studioMode={studioMode as any}
                  selectedKbId={dropdownKbId as any}
                  knowledgeBases={knowledgeBases}
                  onOpen={() => setKbSelectorOpen(true)}
                />
              </div>
              {studioInput.trim() ? (
                <button
                  onClick={handleStudioSubmit}
                  disabled={studioIsSubmitting}
                  className={`w-9 h-9 rounded-full flex items-center justify-center ${
                    studioMode === "rewrite"
                      ? "bg-teal-500 hover:bg-teal-600"
                      : studioMode === "chat"
                        ? "bg-purple-500 hover:bg-purple-600"
                        : "bg-blue-500 hover:bg-blue-600"
                  }`}
                >
                  {studioIsSubmitting ? (
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  ) : (
                    <ArrowUp size={18} className="text-white" />
                  )}
                </button>
              ) : (
                <button
                  onClick={() => toast("Voice input coming soon!")}
                  className="w-9 h-9 rounded-full border border-producer-border/50 hover:bg-producer-hover flex items-center justify-center transition-colors"
                >
                  <Mic size={18} className="text-producer-text-muted" />
                </button>
              )}
            </div>
          )}

          <ComposerStudioBottomToolbar
            studioMode={studioMode}
            modeDropdownOpen={modeDropdownOpen}
            onToggleModeDropdown={() => setModeDropdownOpen(!modeDropdownOpen)}
            onCloseModeDropdown={() => setModeDropdownOpen(false)}
            onSelectGenerate={() => {
              setStudioMode("generate");
              setModeDropdownOpen(false);
              if (!dropdownKbId) {
                toast("Select a Knowledge Base to compose content", {
                  icon: <BookText size={16} />,
                });
                setKbSelectorOpen(true);
              } else {
                studioTextareaRef.current?.focus();
              }
            }}
            onSelectChat={() => {
              setStudioMode("chat");
              setModeDropdownOpen(false);
              if (!dropdownKbId) {
                toast("Select a Knowledge Base to explore ideas", {
                  icon: <BookText size={16} />,
                });
                setKbSelectorOpen(true);
              } else {
                studioTextareaRef.current?.focus();
              }
            }}
            onSelectRewrite={() => {
              setStudioMode("rewrite");
              setModeDropdownOpen(false);
              studioTextareaRef.current?.focus();
            }}
            selectedKbId={dropdownKbId}
            knowledgeBases={knowledgeBases}
            onOpenKbSelector={() => setKbSelectorOpen(true)}
            onClickPlus={() => {
              setPreviousView("studio");
              setCurrentView("kb-upload");
            }}
            studioInputHasText={!!studioInput.trim()}
            isSubmitting={studioIsSubmitting}
            onSubmit={handleStudioSubmit}
            onVoiceClick={() => toast("Voice input coming soon!")}
          />
        </div>
      </div>

      {/* Mode Chips - Quick mode switching, opens KB selector if needed */}
      <div className="flex flex-wrap items-center justify-center gap-3 mt-6 px-4">
        <button
          onClick={() => {
            setStudioMode("chat");
            if (!dropdownKbId) {
              toast("Select a Knowledge Base to explore ideas", { icon: <BookText size={16} /> });
              setKbSelectorOpen(true);
            } else {
              studioTextareaRef.current?.focus();
            }
          }}
          className="px-4 py-2 rounded-full border border-producer-border text-14 text-producer-text-muted hover:bg-producer-hover transition-all"
        >
          Explore ideas
        </button>
        <button
          type="button"
          onClick={() => {
            setStudioMode("generate");
            if (!dropdownKbId) {
              toast("Select a Knowledge Base to compose content", { icon: <BookText size={16} /> });
              setKbSelectorOpen(true);
            } else {
              studioTextareaRef.current?.focus();
            }
          }}
          className="px-4 py-2 rounded-full border border-producer-border text-14 text-producer-text-muted hover:bg-producer-hover transition-all flex items-center gap-2"
        >
          Compose content
          <span
            role="button"
            tabIndex={0}
            onClick={(e) => {
              e.stopPropagation();
              setStudioMode("generate");
              setSettingsOverlayOpen(true);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                e.stopPropagation();
                setStudioMode("generate");
                setSettingsOverlayOpen(true);
              }
            }}
            className="p-0.5 rounded hover:bg-producer-bg-tertiary transition-all"
            title="Customize Compose settings"
          >
            <Settings size={14} className="text-producer-text-muted" />
          </span>
        </button>
        <button
          type="button"
          onClick={() => {
            setStudioMode("rewrite");
            studioTextareaRef.current?.focus();
          }}
          className="px-4 py-2 rounded-full border border-producer-border text-14 text-producer-text-muted hover:bg-producer-hover transition-all flex items-center gap-2"
        >
          Clarify writing
          <span
            role="button"
            tabIndex={0}
            onClick={(e) => {
              e.stopPropagation();
              setStudioMode("rewrite");
              setSettingsOverlayOpen(true);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                e.stopPropagation();
                setStudioMode("rewrite");
                setSettingsOverlayOpen(true);
              }
            }}
            className="p-0.5 rounded hover:bg-producer-bg-tertiary transition-all"
            title="Customize Clarify settings"
          >
            <Settings size={14} className="text-producer-text-muted" />
          </span>
        </button>
      </div>

      {/* Mode Info Cards - COMMENTED OUT Dec 16, 2025 - See TODO.md for pending decision */}
      {/* {!simpleView &&
        clarifyMessages.length === 0 &&
        generateMessages.length === 0 &&
        chatMessages.length === 0 &&
        (() => {
          const exploreModelId = writingAssistModelsData?.default_model_id || "claude-haiku-3.5";
          const exploreModel = writingAssistModelsData?.models?.find(
            (m: any) => m.id === exploreModelId && m.default_for?.includes("kb_chat"),
          );
          const exploreModelName = exploreModel?.display_name || "Claude Haiku 3.5";

          const composeModelId = kbGenerationSettings.llmModel || llmModelsData?.default_model_id || "";
          const composeModel = llmModelsData?.models?.find((m: any) => m.id === composeModelId);
          const composeModelName = composeModel?.display_name || composeModelId || "Loading...";

          const clarifyModelId = rewriterSettings.llmModel || writingAssistModelsData?.default_model_id || "";
          const clarifyModel = writingAssistModelsData?.models?.find((m: any) => m.id === clarifyModelId);
          const clarifyModelName = clarifyModel?.display_name || clarifyModelId || "Loading...";

          return (
            <div className="flex items-stretch justify-center gap-3 mt-6 px-4 w-full max-w-3xl mx-auto">
              <div
                className="flex-1 p-4 rounded-xl border border-producer-border bg-producer-card hover:bg-producer-hover transition-colors cursor-pointer"
                onClick={() => {
                  setStudioMode("chat");
                  if (!dropdownKbId) {
                    toast("Select a Knowledge Base to explore ideas", { icon: <BookText size={16} /> });
                    setKbSelectorOpen(true);
                  } else {
                    studioTextareaRef.current?.focus();
                  }
                }}
              >
                <div className="text-14 font-medium text-producer-text-primary">Explore</div>
                <p className="text-12 text-producer-text-muted mt-1">{exploreModelName} (fixed)</p>
              </div>

              <div
                className="flex-1 p-4 rounded-xl border border-producer-border bg-producer-card hover:bg-producer-hover transition-colors cursor-pointer"
                onClick={() => {
                  setStudioMode("generate");
                  if (!dropdownKbId) {
                    toast("Select a Knowledge Base to compose content", { icon: <BookText size={16} /> });
                    setKbSelectorOpen(true);
                  } else {
                    studioTextareaRef.current?.focus();
                  }
                }}
              >
                <div className="text-14 font-medium text-producer-text-primary">Compose</div>
                <p className="text-12 text-producer-text-muted mt-1">{composeModelName}</p>
              </div>

              <div
                className="flex-1 p-4 rounded-xl border border-producer-border bg-producer-card hover:bg-producer-hover transition-colors cursor-pointer"
                onClick={() => {
                  setStudioMode("rewrite");
                  studioTextareaRef.current?.focus();
                }}
              >
                <div className="text-14 font-medium text-producer-text-primary">Clarify</div>
                <p className="text-12 text-producer-text-muted mt-1">{clarifyModelName}</p>
              </div>
            </div>
          );
        })()} */}
    </div>
  );
}
