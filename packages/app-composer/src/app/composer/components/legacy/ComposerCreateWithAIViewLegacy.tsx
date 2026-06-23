'use client';

import { BookText, Settings } from 'lucide-react';

// Legacy view extracted from /composer page.
// This is the original "Create with AI" ("home") UI that predates the Copilot-style Studio.
// It is intentionally not used in the current Composer navigation/rendering, but is kept
// as a rollback/reference artifact.
//
// If you ever need to temporarily revive it:
// - Render it when currentView === 'home'
// - Pass the same props previously used in page.tsx
//
// Note: Props are intentionally `any` to avoid risky type refactors for a legacy artifact.
export default function ComposerCreateWithAIViewLegacy(props: any) {
  const {
    // Settings
    setSettingsOverlayOpen,

    // Mode + KB dropdown
    sourceMode,
    setSourceMode,
    dropdownKbId,
    setDropdownKbId,
    knowledgeBases,

    // Generate from KB (legacy)
    generateMessages,
    setGenerateMessages,
    generateInput,
    setGenerateInput,
    isGenerating,
    handleStartGenerateConversation,
    handleExecuteGeneration,
    handleUseRefinedPrompt,
    generateMessagesEndRef,

    // Rewrite (legacy)
    formattedResult,
    setFormattedResult,
    scriptTopic,
    setScriptTopic,
    setIsRefined,
    handleGenerateContent,

    // Shared nav
    mutateContentList,
    setSelectedScriptId,
    setCurrentView,

    // KB Chat (legacy)
    chatMessages,
    chatInput,
    setChatInput,
    isChatSending,
    handleSendChatMessage,
    chatMessagesEndRef,

    // Misc
    toast,
    MAX_QUERY_LENGTH: MAX_QUERY_LENGTH_PROP,
  } = props;

  const MAX_QUERY_LENGTH = typeof MAX_QUERY_LENGTH_PROP === 'number' ? MAX_QUERY_LENGTH_PROP : 500;

  return (
    <>
      {/* Generation Form - Always visible */}
      <div
        className="relative rounded-xl p-5 mb-5 border border-producer-border bg-producer-card"
        suppressHydrationWarning
      >
        <div className="mb-5">
          {/* Header with Settings button */}
          <div className="flex items-center justify-between mb-3" suppressHydrationWarning>
            <div className="text-14 font-bold text-producer-text-primary" suppressHydrationWarning>
              What do you want to create?
            </div>
            <button
              onClick={() => setSettingsOverlayOpen(true)}
              className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-13 font-medium text-producer-text-secondary hover:text-producer-text-primary hover:bg-producer-bg-tertiary transition-colors"
              suppressHydrationWarning
            >
              <Settings size={16} />
              Settings
            </button>
          </div>

          {/* Mode Toggle - Three Pipelines */}
          <div className="mb-4" suppressHydrationWarning>
            <div className="grid grid-cols-3 gap-2 mb-3" suppressHydrationWarning>
              <button
                onClick={() => setSourceMode('chat')}
                className={`py-2.5 px-3 rounded-lg text-13 font-semibold transition-colors ${
                  sourceMode === 'chat'
                    ? 'bg-green-600 text-white'
                    : 'bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary'
                }`}
              >
                Explore Ideas
              </button>
              <button
                onClick={() => setSourceMode('generate')}
                className={`py-2.5 px-3 rounded-lg text-13 font-semibold transition-colors ${
                  sourceMode === 'generate'
                    ? 'bg-blue-600 text-white'
                    : 'bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary'
                }`}
              >
                Compose Content
              </button>
              <button
                onClick={() => setSourceMode('rewrite')}
                className={`py-2.5 px-3 rounded-lg text-13 font-semibold transition-colors ${
                  sourceMode === 'rewrite'
                    ? 'bg-purple-600 text-white'
                    : 'bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary'
                }`}
              >
                Clarify Writing
              </button>
            </div>

            {/* KB Dropdown - Required for Generate & Chat modes */}
            {(sourceMode === 'generate' || sourceMode === 'chat') && (
              <div className="mb-3">
                <select
                  value={dropdownKbId || ''}
                  onChange={(e) => setDropdownKbId(e.target.value || null)}
                  className="w-full px-3 py-2.5 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
                >
                  <option value="">Select Knowledge Base...</option>
                  {knowledgeBases.map((kb: any) => (
                    <option key={kb.id} value={kb.id}>
                      {kb.display_name || kb.name} ({kb.total_videos || 0} items)
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {/* Generate from KB - Chat Interface */}
          {sourceMode === 'generate' && dropdownKbId && (
            <div className="mb-4 rounded-xl border border-producer-border overflow-hidden flex flex-col h-[600px]">
              {/* Chat Header */}
              <div className="p-4 border-b border-producer-border flex-shrink-0">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <h3 className="text-15 font-semibold text-producer-text-primary">Generate Content from KB</h3>
                    <p className="text-12 text-producer-text-muted mt-1">
                      Describe what you want to create - I&apos;ll guide you through refinement and generation
                    </p>
                  </div>
                  {generateMessages.length > 0 && (
                    <button
                      onClick={() => {
                        setGenerateMessages([]);
                        setGenerateInput('');
                        toast.success('Chat cleared');
                      }}
                      className="ml-4 px-3 py-1.5 rounded-lg bg-producer-bg-tertiary hover:bg-red-600/20 text-producer-text-muted hover:text-red-400 text-11 font-semibold transition-colors border border-producer-border hover:border-red-500/30"
                      title="Clear conversation and start over"
                    >
                      Clear Chat
                    </button>
                  )}
                </div>
              </div>

              {/* Conversation Messages - Scrollable */}
              <div className="flex-1 overflow-y-auto p-4 space-y-4 min-h-0">
                {generateMessages.length === 0 ? (
                  <div className="h-full flex items-center justify-center">
                    <div className="text-center p-8">
                      <div className="text-16 font-bold mb-2 text-producer-text-primary">Let&apos;s create something amazing</div>
                      <div className="text-13 text-producer-text-muted max-w-md mx-auto">
                        Describe your content idea:
                        <ul className="mt-2 text-left list-disc list-inside">
                          <li>&quot;Create a beginner-friendly guide to quantum physics&quot;</li>
                          <li>&quot;Write a motivational speech about overcoming failure&quot;</li>
                          <li>&quot;Explain blockchain technology using simple analogies&quot;</li>
                        </ul>
                      </div>
                    </div>
                  </div>
                ) : (
                  generateMessages.map((message: any) => (
                    <div key={message.id} className="space-y-2">
                      {/* User Request */}
                      {message.type === 'user_request' && (
                        <div className="flex justify-end">
                          <div className="max-w-[80%] bg-blue-600 text-white rounded-lg p-3">
                            <div className="text-13 leading-relaxed whitespace-pre-wrap">{message.content}</div>
                          </div>
                        </div>
                      )}

                      {/* Refine Offer - Shows refined prompt when usePromptHelper is OFF */}
                      {message.type === 'refine_offer' && (
                        <div className="flex justify-start">
                          <div className="max-w-[90%] w-full">
                            <div className="bg-purple-600/20 border border-purple-500/30 text-producer-text-primary rounded-lg p-4 mb-3">
                              <div className="text-11 font-semibold text-purple-400 mb-2 uppercase tracking-wide">Refined Prompt</div>
                              <div className="text-13 leading-relaxed whitespace-pre-wrap">{message.content}</div>
                            </div>
                            <div className="flex gap-2">
                              <button
                                onClick={() => {
                                  const originalQuery = message.metadata?.original_query || '';
                                  handleExecuteGeneration(message.content, originalQuery);
                                }}
                                disabled={isGenerating}
                                className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-12 font-semibold transition-colors disabled:opacity-50"
                              >
                                Use This & Generate
                              </button>
                              <button
                                onClick={() => {
                                  if (message.metadata?.refined_prompt) {
                                    setGenerateInput(message.metadata.refined_prompt);
                                  }
                                }}
                                className="px-4 py-2 rounded-lg border border-producer-border hover:bg-producer-input text-producer-text-primary text-12 font-semibold transition-colors"
                              >
                                Edit Prompt
                              </button>
                            </div>
                          </div>
                        </div>
                      )}

                      {/* Refined Prompt */}
                      {message.type === 'refined_prompt' && (
                        <div className="flex justify-start">
                          <div className="max-w-[80%]">
                            <div className="bg-purple-600/20 border border-purple-500/30 text-producer-text-primary rounded-lg p-3 mb-2">
                              <div className="text-11 font-semibold text-purple-400 mb-1">REFINED PROMPT</div>
                              <div className="text-13 leading-relaxed whitespace-pre-wrap font-mono">{message.content}</div>
                            </div>
                            <div className="flex gap-2">
                              <button
                                onClick={handleUseRefinedPrompt}
                                disabled={isGenerating}
                                className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-12 font-semibold transition-colors disabled:opacity-50"
                              >
                                Use & Generate
                              </button>
                            </div>
                          </div>
                        </div>
                      )}

                      {/* Generating - shows loading dots OR streaming content */}
                      {message.type === 'generating' && (
                        <div className="flex justify-start">
                          <div className="max-w-[90%] w-full text-producer-text-primary rounded-lg p-4 border border-blue-500/30">
                            {message.isStreaming && message.streamedContent ? (
                              <>
                                <div className="text-11 font-semibold text-blue-400 mb-2 uppercase tracking-wide">Generating...</div>
                                <div className="text-13 leading-relaxed whitespace-pre-wrap">
                                  {message.streamedContent}
                                  <span className="inline-block w-2 h-4 bg-blue-500 ml-1 animate-pulse" />
                                </div>
                              </>
                            ) : (
                              <div className="flex items-center gap-2">
                                <div className="flex gap-1">
                                  <span className="w-2 h-2 bg-blue-500 rounded-full animate-bounce"></span>
                                  <span className="w-2 h-2 bg-blue-500 rounded-full animate-bounce [animation-delay:150ms]"></span>
                                  <span className="w-2 h-2 bg-blue-500 rounded-full animate-bounce [animation-delay:300ms]"></span>
                                </div>
                                <span className="text-13">{message.content}</span>
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Completed */}
                      {message.type === 'completed' && (
                        <div className="flex justify-start">
                          <div className="max-w-[90%] border border-green-500/30 text-producer-text-primary rounded-lg p-4">
                            <div className="flex items-center justify-between mb-2">
                              <div className="text-11 font-semibold text-green-400">
                                {message.isStreaming ? 'GENERATING...' : 'CONTENT GENERATED'}
                              </div>
                              {!message.isStreaming && (
                                <div className="flex gap-1 text-10 text-producer-text-muted">
                                  {message.metadata?.sources_count && (
                                    <span className="border border-producer-border px-2 py-0.5 rounded">
                                      {message.metadata.sources_count} sources
                                    </span>
                                  )}
                                  {message.metadata?.cost_usd !== undefined && (
                                    <span className="border border-producer-border px-2 py-0.5 rounded">
                                      ${message.metadata.cost_usd.toFixed(3)}
                                    </span>
                                  )}
                                  {message.metadata?.llm_used && (
                                    <span className="border border-producer-border px-2 py-0.5 rounded">{message.metadata.llm_used}</span>
                                  )}
                                </div>
                              )}
                            </div>
                            <div className="text-13 leading-relaxed whitespace-pre-wrap mb-3 max-h-[300px] overflow-y-auto">
                              {message.isStreaming ? (
                                <>
                                  {message.streamedContent}
                                  <span className="inline-block w-2 h-4 bg-green-500 ml-1 animate-pulse" />
                                </>
                              ) : (
                                message.content
                              )}
                            </div>
                            {!message.isStreaming && (
                              <div className="flex gap-2 pt-2 border-t border-green-500/20">
                                <button
                                  onClick={() => {
                                    navigator.clipboard.writeText(message.content);
                                    toast.success('Copied to clipboard!');
                                  }}
                                  className="px-3 py-1.5 rounded-lg border border-producer-border hover:bg-producer-input text-producer-text-primary text-11 font-semibold transition-colors"
                                >
                                  Copy
                                </button>
                                <button
                                  onClick={() => {
                                    const blob = new Blob([message.content], { type: 'text/plain' });
                                    const url = URL.createObjectURL(blob);
                                    const a = document.createElement('a');
                                    a.href = url;
                                    a.download = `script-${Date.now()}.txt`;
                                    a.click();
                                    URL.revokeObjectURL(url);
                                  }}
                                  className="px-3 py-1.5 rounded-lg border border-producer-border hover:bg-producer-input text-producer-text-primary text-11 font-semibold transition-colors"
                                >
                                  Download
                                </button>
                                {message.metadata?.script_id && (
                                  <button
                                    onClick={async () => {
                                      await mutateContentList('/api/content?page=1&page_size=50');
                                      setSelectedScriptId(message.metadata?.script_id || null);
                                      setCurrentView('script-detail');
                                    }}
                                    className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-11 font-semibold transition-colors"
                                  >
                                    View Full Script
                                  </button>
                                )}
                              </div>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  ))
                )}

                {/* Invisible div for auto-scroll */}
                <div ref={generateMessagesEndRef} />
              </div>

              {/* Input Area - Fixed at bottom */}
              <div className="p-4 border-t border-producer-border flex-shrink-0">
                <div className="flex flex-col gap-1">
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={generateInput}
                      onChange={(e) => setGenerateInput(e.target.value.slice(0, MAX_QUERY_LENGTH))}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && !e.shiftKey) {
                          e.preventDefault();
                          handleStartGenerateConversation();
                        }
                      }}
                      maxLength={MAX_QUERY_LENGTH}
                      disabled={isGenerating}
                      placeholder="Describe what you want to create..."
                      className="flex-1 px-4 py-3 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary text-14 placeholder-producer-text-muted focus:outline-none focus:border-blue-500 disabled:opacity-50"
                    />
                    <button
                      onClick={handleStartGenerateConversation}
                      disabled={!generateInput.trim() || isGenerating}
                      className="px-6 py-3 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold text-14 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      {isGenerating ? 'Processing...' : 'Start'}
                    </button>
                  </div>
                  <div
                    className={`text-11 text-right ${
                      generateInput.length > MAX_QUERY_LENGTH * 0.9 ? 'text-amber-500' : 'text-producer-text-muted'
                    }`}
                  >
                    {generateInput.length}/{MAX_QUERY_LENGTH}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Rewrite Mode - Show input OR result */}
          {sourceMode === 'rewrite' && (
            <div suppressHydrationWarning>
              {formattedResult ? (
                <div className="rounded-xl border border-green-500/30 bg-producer-card flex flex-col min-h-[calc(100vh-400px)]">
                  <div className="flex items-center justify-between p-4 border-b border-producer-border flex-shrink-0">
                    <div className="flex items-center gap-2">
                      <div className="w-2 h-2 rounded-full bg-green-500"></div>
                      <span className="text-15 font-semibold text-producer-text-primary">Formatted Result</span>
                      <span className="text-12 text-producer-text-muted">({formattedResult.wordCount} words)</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(formattedResult.content);
                          toast.success('Copied to clipboard');
                        }}
                        className="px-3 py-1.5 rounded-lg text-12 font-medium text-producer-text-secondary hover:text-producer-text-primary hover:bg-producer-hover transition-colors border border-producer-border"
                      >
                        Copy
                      </button>
                      <button
                        onClick={() => {
                          toast.info('Add to KB coming soon');
                        }}
                        className="px-3 py-1.5 rounded-lg text-12 font-medium text-producer-text-secondary hover:text-producer-text-primary hover:bg-producer-hover transition-colors border border-producer-border"
                      >
                        Add to KB
                      </button>
                      <button
                        onClick={() => {
                          setCurrentView('generated-scripts');
                          setSelectedScriptId(formattedResult.id);
                        }}
                        className="px-3 py-1.5 rounded-lg text-12 font-medium text-white bg-blue-600 hover:bg-blue-700 transition-colors"
                      >
                        View in Library
                      </button>
                    </div>
                  </div>

                  <div className="flex-1 overflow-y-auto p-5">
                    <div className="text-14 leading-relaxed text-producer-text-primary whitespace-pre-wrap">{formattedResult.content}</div>
                  </div>

                  <div className="flex items-center justify-between p-4 border-t border-producer-border flex-shrink-0">
                    <div className="text-12 text-producer-text-muted">
                      Model: {formattedResult.llmUsed} | Cost: ${formattedResult.costUsd.toFixed(4)}
                    </div>
                    <button
                      onClick={() => {
                        setFormattedResult(null);
                        setScriptTopic('');
                      }}
                      className="px-4 py-2 rounded-lg text-13 font-semibold text-blue-400 hover:text-blue-300 hover:bg-blue-500/10 transition-colors"
                    >
                      Format New Text
                    </button>
                  </div>
                </div>
              ) : (
                <div className="rounded-xl border border-producer-border overflow-hidden flex flex-col h-[650px]">
                  <div className="p-4 border-b border-producer-border flex-shrink-0">
                    <h3 className="text-15 font-semibold text-producer-text-primary">Clarify Your Writing</h3>
                    <p className="text-12 text-producer-text-muted mt-1">
                      Paste your text below. The AI will fix grammar, add paragraph breaks, and organize your thoughts while preserving your words.
                    </p>
                  </div>

                  <div className="flex-1 p-4 relative min-h-0">
                    <textarea
                      value={scriptTopic}
                      onChange={(e) => {
                        setScriptTopic(e.target.value);
                        setIsRefined(false);
                      }}
                      disabled={isGenerating}
                      className="w-full h-full p-4 rounded-lg border border-producer-border resize-none text-14 leading-relaxed bg-producer-input text-producer-text-primary placeholder-producer-text-muted focus:outline-none disabled:opacity-50 disabled:cursor-not-allowed"
                      placeholder="Paste or type your content here...\n\nExample: Journal entries, voice ramble transcripts, rough drafts, meeting notes, etc."
                      suppressHydrationWarning
                    />
                    {isGenerating && (
                      <div className="absolute inset-4 bg-producer-bg-primary/80 rounded-lg flex items-center justify-center">
                        <div className="text-center">
                          <div className="animate-spin w-8 h-8 border-3 border-blue-500 border-t-transparent rounded-full mx-auto mb-3"></div>
                          <div className="text-14 font-semibold text-producer-text-primary">Formatting your text...</div>
                          <div className="text-12 text-producer-text-muted mt-1">This usually takes 5-15 seconds</div>
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="p-4 border-t border-producer-border flex-shrink-0">
                    <div className="flex items-center justify-between">
                      <div className="text-12 text-producer-text-muted">
                        {scriptTopic.trim() ? `${scriptTopic.trim().split(/\s+/).length} words` : '0 words'}
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          disabled={true}
                          title="Feature coming soon!"
                          className="px-4 py-3 rounded-lg text-14 font-semibold text-producer-text-muted bg-producer-bg-tertiary cursor-not-allowed opacity-50"
                        >
                          Refine Prompt
                        </button>
                        <button
                          onClick={handleGenerateContent}
                          disabled={isGenerating || !scriptTopic.trim()}
                          className="px-6 py-3 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold text-14 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                          {isGenerating ? 'Formatting...' : 'Format My Text'}
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* KB Chat Interface - Only show in chat mode */}
          {sourceMode === 'chat' && dropdownKbId && (
            <div className="mb-4 rounded-xl border border-producer-border overflow-hidden flex flex-col h-[600px]">
              <div className="p-4 border-b border-producer-border flex-shrink-0">
                <h3 className="text-15 font-semibold text-producer-text-primary">Chat with Your Knowledge Base</h3>
                <p className="text-12 text-producer-text-muted mt-1">Ask questions and get AI-powered answers from your content</p>
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-4 min-h-0">
                {chatMessages.length === 0 ? (
                  <div className="h-full flex items-center justify-center">
                    <div className="text-center p-8">
                      <div className="text-16 font-bold mb-2 text-producer-text-primary">Start a conversation</div>
                      <div className="text-13 text-producer-text-muted max-w-md mx-auto">
                        Ask questions like:
                        <ul className="mt-2 text-left list-disc list-inside">
                          <li>&quot;What topics are covered in this KB?&quot;</li>
                          <li>&quot;Give me the top 5 lessons&quot;</li>
                          <li>&quot;Summarize Week 2&quot;</li>
                        </ul>
                      </div>
                    </div>
                  </div>
                ) : (
                  chatMessages.map((msg: any) => (
                    <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                      <div
                        className={`max-w-[80%] rounded-lg p-3 ${
                          msg.role === 'user'
                            ? 'bg-blue-600 text-white'
                            : 'text-producer-text-primary border border-producer-border'
                        }`}
                      >
                        <div className="text-14 whitespace-pre-wrap">
                          {msg.isStreaming ? (
                            <>
                              {msg.streamedContent}
                              <span className="inline-block w-0.5 h-5 bg-blue-400 ml-0.5 animate-[blink_1s_ease-in-out_infinite]" />
                            </>
                          ) : (
                            msg.content
                          )}
                        </div>
                        {msg.role === 'assistant' && !msg.isStreaming && (
                          <div className="mt-2 pt-2 border-t border-producer-border/30 flex items-center justify-between text-11">
                            <span className="text-producer-text-muted">
                              <BookText size={14} className="inline-block mr-1" />
                              {msg.sources_count} sources • ${msg.cost_usd?.toFixed(4) || '0.0000'}
                            </span>
                            <div className="flex gap-2">
                              <button
                                onClick={() => {
                                  navigator.clipboard.writeText(msg.content);
                                  toast.success('Copied to clipboard');
                                }}
                                className="px-2 py-1 rounded hover:bg-producer-hover transition-colors text-producer-text-secondary hover:text-producer-text-primary"
                              >
                                Copy
                              </button>
                              <button
                                onClick={() => {
                                  const blob = new Blob([msg.content], { type: 'text/plain' });
                                  const url = URL.createObjectURL(blob);
                                  const a = document.createElement('a');
                                  a.href = url;
                                  a.download = `kb-chat-${Date.now()}.txt`;
                                  a.click();
                                  URL.revokeObjectURL(url);
                                  toast.success('Downloaded');
                                }}
                                className="px-2 py-1 rounded hover:bg-producer-hover transition-colors text-producer-text-secondary hover:text-producer-text-primary"
                              >
                                Download
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  ))
                )}
                {isChatSending && !chatMessages.some((m: any) => m.isStreaming) && (
                  <div className="flex justify-start">
                    <div className="max-w-[80%] rounded-lg p-3 border border-producer-border">
                      <div className="flex items-center gap-2 text-14 text-producer-text-muted">
                        <span className="animate-pulse">●</span>
                        <span className="animate-pulse [animation-delay:0.2s]">●</span>
                        <span className="animate-pulse [animation-delay:0.4s]">●</span>
                      </div>
                    </div>
                  </div>
                )}
                <div ref={chatMessagesEndRef} />
              </div>

              <div className="p-4 border-t border-producer-border flex-shrink-0">
                <div className="flex flex-col gap-1">
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value.slice(0, MAX_QUERY_LENGTH))}
                      onKeyPress={(e) => {
                        if (e.key === 'Enter' && !e.shiftKey && chatInput.trim() && !isChatSending) {
                          e.preventDefault();
                          handleSendChatMessage();
                        }
                      }}
                      maxLength={MAX_QUERY_LENGTH}
                      disabled={isChatSending}
                      placeholder="Ask a question about your knowledge base..."
                      className="flex-1 px-4 py-3 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary text-14 placeholder-producer-text-muted focus:outline-none focus:border-blue-500 disabled:opacity-50"
                    />
                    <button
                      onClick={handleSendChatMessage}
                      disabled={!chatInput.trim() || isChatSending}
                      className="px-6 py-3 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold text-14 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      {isChatSending ? 'Sending...' : 'Send'}
                    </button>
                  </div>
                  <div
                    className={`text-11 text-right ${
                      chatInput.length > MAX_QUERY_LENGTH * 0.9 ? 'text-amber-500' : 'text-producer-text-muted'
                    }`}
                  >
                    {chatInput.length}/{MAX_QUERY_LENGTH}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
