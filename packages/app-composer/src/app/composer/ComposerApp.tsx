"use client";

import { STUDIO_APPS } from "@/components/studio/chrome/studio-apps";
import { StudioChrome } from "@/components/studio/chrome/studio-chrome";
import { API_BASE_URL, fetcher } from "@/lib/api";
import { swrPollingOptions } from '@/lib/polling';
import toast from "@/lib/toast";
import { BookText, Check, CircleX, Database, Eye, Layers, Library, ListPlus, Mic, Pencil, Save, ScrollText, Sparkles, SquarePen, Wand2, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import useSWR, { mutate } from "swr";
import ComposerGeneratedScriptsView from "./components/ComposerGeneratedScriptsView";
import ComposerKbSelectorModal from "./components/ComposerKbSelectorModal";
import ComposerLeftSidebar from "./components/ComposerLeftSidebar";
import ComposerOverlayAutosaveFooter from "./components/ComposerOverlayAutosaveFooter";
import ComposerOverlayBlacklistTermsReadOnly from "./components/ComposerOverlayBlacklistTermsReadOnly";
import ComposerOverlayContentFrameworksChips from "./components/ComposerOverlayContentFrameworksChips";
import ComposerOverlayContentLengthSlider from "./components/ComposerOverlayContentLengthSlider";
import ComposerOverlayOutputLengthChips from "./components/ComposerOverlayOutputLengthChips";
import ComposerOverlaySpeakingStyleChips from "./components/ComposerOverlaySpeakingStyleChips";
import ComposerOverlayStructureEnhancementsChips from "./components/ComposerOverlayStructureEnhancementsChips";
import ComposerProfileView from "./components/ComposerProfileView";
import ComposerRightSidebarAdjustYourScriptCard from "./components/ComposerRightSidebarAdjustYourScriptCard";
import ComposerRightSidebarCostBreakdownCard from "./components/ComposerRightSidebarCostBreakdownCard";
import ComposerRightSidebarKnowledgeBaseCard from "./components/ComposerRightSidebarKnowledgeBaseCard";
import ComposerSourceContentView from "./components/ComposerSourceContentView";
import ComposerStudioView from "./components/ComposerStudioView";
import KBBuildModal from "./components/KBBuildModal";
import TranscriptEditor from "./components/TranscriptEditor";
import { COMPOSER_API_KEYS, COMPOSER_APP_ID, COMPOSER_CHROME_STORAGE_KEYS, COMPOSER_WORKSPACE_STORAGE_KEYS, composerContentAddToKbRoute, composerContentRoute, composerContentTitleRoute, composerJobRoute, composerKbGeneratedContentKey, composerKbVideosKey, composerKbVideosRefreshKey, composerTeleprompterScriptUrl, composerVideoRoute, composerYtChannelsKey } from "./composer-boundary";
import styles from "./page.module.css";

// Character limits for inputs
// NOTE: Input character limits are enforced at the component/UX level.

/**
 * Smart paragraph formatter for reading mode.
 * If text has meaningful paragraph breaks (\n\n with substantial content), respects them.
 * Otherwise, splits blob text into paragraphs every 4 sentences for readability.
 */
const formatTextIntoParagraphs = (text: string): string[] => {
  if (!text) return [];
  
  // Normalize: replace single newlines with spaces (common in transcripts)
  const normalizedText = text.replace(/(?<!\n)\n(?!\n)/g, ' ').trim();
  
  // Check if text has meaningful paragraph structure (multiple \n\n with content between)
  const paragraphBreaks = normalizedText.split('\n\n').filter(p => p.trim().length > 0);
  
  // If we have 3+ meaningful paragraphs, respect the existing structure
  if (paragraphBreaks.length >= 3) {
    return paragraphBreaks.map(p => p.trim());
  }
  
  // For blob text or minimal breaks, split into sentences and group every 4
  // Match sentences ending with . ! ? followed by space or end
  const sentenceRegex = /[^.!?]*[.!?]+(?:\s|$)/g;
  const sentences = normalizedText.match(sentenceRegex) || [normalizedText];
  
  const paragraphs: string[] = [];
  const SENTENCES_PER_PARAGRAPH = 4;
  
  for (let i = 0; i < sentences.length; i += SENTENCES_PER_PARAGRAPH) {
    const chunk = sentences.slice(i, i + SENTENCES_PER_PARAGRAPH);
    const paragraph = chunk.join('').trim();
    if (paragraph) {
      paragraphs.push(paragraph);
    }
  }
  
  return paragraphs.length > 0 ? paragraphs : [text];
};

const formatTimestamp = (value?: string | null): string => {
  if (!value) return '';

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);

  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
};

const stripEmojis = (value: string): string => {
  if (!value) return '';

  // Remove common emoji codepoints (Extended Pictographic), ZWJ sequences, and variation selectors.
  // Keeps titles stable across OS/font differences.
  return value
    .replace(/[\p{Extended_Pictographic}\u200D\uFE0F]/gu, '')
    .replace(/\s{2,}/g, ' ')
    .trim();
};

export default function ComposerApp() {
  const [isMounted, setIsMounted] = useState(false);
  const [kbModalOpen, setKbModalOpen] = useState(false);
  const [kbModalDefaultTab] = useState<'youtube' | 'documents' | 'audio'>('youtube');
  const [settingsOverlayOpen, setSettingsOverlayOpen] = useState(false);
  const [previousView, setPreviousView] = useState<'studio' | 'home' | 'content-library' | 'generated-scripts' | 'script-detail' | 'transcript-editor' | 'profile' | 'kb-upload'>('studio'); // Track view before profile for toggle
  
  // Helper function for localStorage state - SSR-safe version
  const useLocalStorage = <T,>(key: string, initialValue: T): [T, (value: T) => void] => {
    // Always start with initialValue for SSR consistency
    const [storedValue, setStoredValue] = useState<T>(initialValue);
    const [isHydrated, setIsHydrated] = useState(false);
    
    // Sync with localStorage after hydration
    useEffect(() => {
      if (!isHydrated) {
        try {
          const item = window.localStorage.getItem(key);
          if (item) {
            setStoredValue(JSON.parse(item));
          }
        } catch (error) {
          console.warn(`Error loading localStorage key "${key}":`, error);
        }
        setIsHydrated(true);
      }
    }, [key, isHydrated]);
    
    const setValue = useCallback((value: T) => {
      try {
        setStoredValue(value);
        window.localStorage.setItem(key, JSON.stringify(value));
      } catch (error) {
        console.warn(`Error saving localStorage key "${key}":`, error);
      }
    }, [key]);
    
    return [storedValue, setValue];
  };
  
  // View state management (with localStorage persistence)
  const [currentView, setCurrentView] = useLocalStorage<'studio' | 'home' | 'content-library' | 'generated-scripts' | 'script-detail' | 'transcript-editor' | 'profile' | 'kb-upload'>(COMPOSER_WORKSPACE_STORAGE_KEYS.currentView, 'studio');

  // Legacy migration: the old "home" (Create with AI) view has been retired in favor of Studio.
  // If a prior session left localStorage on 'home', redirect safely.
  useEffect(() => {
    if (currentView === 'home') {
      setCurrentView('studio');
    }
  }, [currentView, setCurrentView]);
  const [selectedScriptId, setSelectedScriptId] = useState<string | null>(null);
  const [selectedVideoId, setSelectedVideoId] = useState<string | null>(null);
  const [contentLibraryView, setContentLibraryView] = useLocalStorage<'list' | 'grid'>(COMPOSER_WORKSPACE_STORAGE_KEYS.libraryView, 'list');
  const [gridColumns, setGridColumns] = useLocalStorage<number>(COMPOSER_WORKSPACE_STORAGE_KEYS.gridColumns, 4); // Grid column count (2-5)
  const [selectedKbId, setSelectedKbId] = useState<string | null>(null); // Sidebar KB filter (content library) - no persistence
  const [dropdownKbId, setDropdownKbId] = useLocalStorage<string | null>(COMPOSER_WORKSPACE_STORAGE_KEYS.dropdownKb, null); // Create with AI dropdown - persisted
  const [simpleView, setSimpleView] = useLocalStorage<boolean>(COMPOSER_CHROME_STORAGE_KEYS.simpleView, true); // Default: Simple View (sidebars hidden)
  
  // Sidebar states - persisted separately from simpleView toggle
  // Default: left expanded, right collapsed (user's preferred default)
  const [sidebarExpanded, setSidebarExpanded] = useLocalStorage<boolean>(COMPOSER_CHROME_STORAGE_KEYS.leftExpanded, true);
  const [rightSidebarExpanded, setRightSidebarExpanded] = useLocalStorage<boolean>(COMPOSER_CHROME_STORAGE_KEYS.rightExpanded, false);

  const effectiveLeftExpanded = !simpleView && sidebarExpanded;
  const effectiveRightExpanded = !simpleView && rightSidebarExpanded;
  
  // Studio View state
  const [studioInput, setStudioInput] = useState('');
  const [studioMode, setStudioMode] = useState<'idle' | 'generate' | 'rewrite' | 'chat'>('rewrite'); // Default to rewrite (Clarify Writing) - works without KB
  const [studioIsSubmitting, setStudioIsSubmitting] = useState(false);
  const [modeDropdownOpen, setModeDropdownOpen] = useState(false); // Unified mode selector dropdown
  const [kbSelectorOpen, setKbSelectorOpen] = useState(false); // KB selector modal
  const studioTextareaRef = useRef<HTMLTextAreaElement>(null);
  const studioChatScrollRef = useRef<HTMLDivElement>(null);
  
  // Auto-resize textarea for Studio View
  const autoResizeTextarea = (textarea: HTMLTextAreaElement) => {
    textarea.style.height = 'auto';
    textarea.style.height = `${Math.max(80, textarea.scrollHeight)}px`;
  };
  
  // Handle Studio submit (Enter key or send button)
  const handleStudioSubmit = async () => {
    if (!studioInput.trim() || studioIsSubmitting) return;
    
    // Validate KB requirement for generate and chat modes
    if ((studioMode === 'generate' || studioMode === 'chat') && !dropdownKbId) {
      toast.error('Please select a Knowledge Base first');
      return;
    }
    
    setStudioIsSubmitting(true);
    const userText = studioInput.trim();
    
    try {
      if (studioMode === 'rewrite') {
        // Writing Assist mode - Chat-style UI
        // Add user message
        
        const userMessage: ClarifyMessage = {
          id: `user-${Date.now()}`,
          role: 'user',
          content: userText,
          timestamp: new Date(),
        };
        setClarifyMessages(prev => [...prev, userMessage]);
        setStudioInput('');
        
        // Add streaming placeholder for assistant
        const assistantMsgId = `assistant-${Date.now()}`;
        const streamingPlaceholder: ClarifyMessage = {
          id: assistantMsgId,
          role: 'assistant',
          content: '',
          isStreaming: true,
          streamedContent: '',
          timestamp: new Date(),
        };
        setClarifyMessages(prev => [...prev, streamingPlaceholder]);
        
        // Call the rewrite API
        const response = await fetch(COMPOSER_API_KEYS.contentRewrite, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            original_text: userText,
            settings: {
              output_format: rewriterSettings.outputFormat || 'Organize my thoughts',
              structure_enhancements: rewriterSettings.structureEnhancements || ['Paragraph structure', 'Fix grammar'],
              speaking_style: rewriterSettings.speakingStyle || ['Clear & Simple Language'],
              length_preference: rewriterSettings.lengthPreference || 'Same',
            },
            llm_model_id: rewriterSettings.llmModel || writingAssistModelsData?.default_model_id || '',
          }),
        });
        
        if (!response.ok) {
          const errorData = await response.json();
          throw new Error(errorData.detail || 'Failed to process your text');
        }
        
        const result = await response.json();
        const contentItem = result.content_item || result;
        
        // Stream the response for UX
        await simulateStreaming(
          assistantMsgId,
          contentItem.content || '',
          (id, content, isComplete) => {
            setClarifyMessages(prev => prev.map(msg =>
              msg.id === id
                ? {
                    ...msg,
                    streamedContent: content,
                    content: isComplete ? contentItem.content : msg.content,
                    isStreaming: !isComplete,
                    wordCount: isComplete ? contentItem.word_count : undefined,
                    costUsd: isComplete ? contentItem.cost_usd : undefined,
                    contentItemId: isComplete ? contentItem.id : undefined,
                    llmUsed: isComplete ? contentItem.llm_used : undefined,
                  }
                : msg
            ));
          },
          12
        );
        
        // Refresh content list
        mutate(COMPOSER_API_KEYS.contentList);
        
      } else if (studioMode === 'generate') {
        // Compose Content mode - Generate from KB
        // Two paths based on usePromptHelper setting:
        // - ON (default): Auto-refine, seamless one-shot generation
        // - OFF: Show refined prompt, let user choose to use/edit/skip
        
        // Add user request message
        const userMsgId = `user-${Date.now()}`;
        const userMessage: GenerateMessage = {
          id: userMsgId,
          type: 'user_request',
          content: userText,
          timestamp: new Date(),
        };
        setGenerateMessages(prev => [...prev, userMessage]);
        setStudioInput('');
        
        if (kbGenerationSettings.usePromptHelper) {
          // AUTO-REFINE PATH: Seamless generation with AI prompt helper
          // Add generating placeholder
          const genMsgId = `gen-${Date.now()}`;
          const generatingMessage: GenerateMessage = {
            id: genMsgId,
            type: 'generating',
            content: 'Refining prompt & generating content...',
            isStreaming: true,
            timestamp: new Date(),
          };
          setGenerateMessages(prev => [...prev, generatingMessage]);
          
          // Call generate API (server-side handles refinement via refine_prompt: true)
          const response = await fetch(COMPOSER_API_KEYS.contentGenerate, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              kb_id: dropdownKbId,
              topic: userText,
              settings: {
                duration: kbGenerationSettings.scriptDuration || 7,
                style: kbGenerationSettings.speakingStyle?.[0] || 'Conversational',
                output_format: kbGenerationSettings.outputFormat || 'Single Script',
              },
              llm_model_id: kbGenerationSettings.llmModel || undefined,
              refine_prompt: true,  // AI Prompt Helper is ON
              tts_ready: kbGenerationSettings.ttsReady || false,  // TTS-Ready output mode
            }),
          });
          
          if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Generation failed');
          }
          
          const result = await response.json();
          const contentItem = result.content_item;
          
          // Stream the generated content for UX
          await simulateStreaming(
            genMsgId,
            contentItem.content || '',
            (id, content, isComplete) => {
              setGenerateMessages(prev => prev.map(msg =>
                msg.id === id
                  ? {
                      ...msg,
                      type: isComplete ? 'completed' : 'generating',
                      streamedContent: content,
                      content: isComplete ? contentItem.content : msg.content,
                      isStreaming: !isComplete,
                      metadata: isComplete ? {
                        script_id: contentItem.id,
                        script_title: contentItem.title,
                        script_content: contentItem.content,
                        word_count: contentItem.word_count,
                        sources_count: contentItem.sources_count,
                        // Backend already includes refinement cost in cost_usd, don't double-count
                        cost_usd: contentItem.cost_usd || 0,
                        llm_used: contentItem.model_used,
                        refined_prompt: result.refined_prompt,
                      } : undefined,
                    }
                  : msg
              ));
            },
            20  // Stream first 20 lines for generated content
          );
          
          // Refresh content list
          mutate(COMPOSER_API_KEYS.contentList);
          
        } else {
          // MANUAL PATH: Show refined prompt, let user choose
          // First, get the refined prompt
          const refineResponse = await fetch(COMPOSER_API_KEYS.promptRefine, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              base_prompt: userText,
              kb_id: dropdownKbId,
              settings: {
                duration: kbGenerationSettings.scriptDuration || 7,
                style: kbGenerationSettings.speakingStyle?.[0] || 'Conversational',
              },
            }),
          });
          
          if (!refineResponse.ok) {
            const errorData = await refineResponse.json();
            throw new Error(errorData.detail || 'Prompt refinement failed');
          }
          
          const refineResult = await refineResponse.json();
          
          // Add refine offer message with the refined prompt
          const refineMsgId = `refine-${Date.now()}`;
          const refineMessage: GenerateMessage = {
            id: refineMsgId,
            type: 'refine_offer',
            content: refineResult.refined_prompt,
            metadata: {
              original_query: userText,
              refined_prompt: refineResult.refined_prompt,
            },
            timestamp: new Date(),
          };
          setGenerateMessages(prev => [...prev, refineMessage]);
        }
      } else if (studioMode === 'chat') {
        // Explore Ideas mode - KB Chat with reasoning capability
        // Add user message to chat
        const userMessage: ChatMessage = {
          id: `user-${Date.now()}`,
          role: 'user',
          content: userText,
          timestamp: new Date(),
        };
        setChatMessages(prev => [...prev, userMessage]);
        setStudioInput('');
        
        // Add streaming placeholder for assistant
        const assistantMsgId = `assistant-${Date.now()}`;
        const streamingPlaceholder: ChatMessage = {
          id: assistantMsgId,
          role: 'assistant',
          content: '',
          isStreaming: true,
          streamedContent: '',
          timestamp: new Date(),
        };
        setChatMessages(prev => [...prev, streamingPlaceholder]);
        
        // Call the KB Chat API (Explore Ideas endpoint)
        const response = await fetch(COMPOSER_API_KEYS.kbChat, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            kb_id: dropdownKbId,
            question: userText,
          }),
        });
        
        if (!response.ok) {
          const errorData = await response.json();
          throw new Error(errorData.detail || 'Failed to explore your knowledge base');
        }
        
        const result = await response.json();
        
        // Stream the response for UX
        await simulateStreaming(
          assistantMsgId,
          result.answer || '',
          (id, content, isComplete) => {
            setChatMessages(prev => prev.map(msg =>
              msg.id === id
                ? {
                    ...msg,
                    streamedContent: content,
                    content: isComplete ? result.answer : msg.content,
                    isStreaming: !isComplete,
                    sources_count: isComplete ? result.sources_count : undefined,
                    cost_usd: isComplete ? result.cost_usd : undefined,
                  }
                : msg
            ));
          },
          15  // Stream first 15 lines for explore responses
        );
      }
    } catch (error: any) {
      console.error('Studio submit error:', error);
      toast.error(error.message || 'Something went wrong. Please try again.');
      
      // Remove streaming message on error (for rewrite mode)
      if (studioMode === 'rewrite') {
        setClarifyMessages(prev => prev.filter(msg => !msg.isStreaming));
      }
    } finally {
      setStudioIsSubmitting(false);
    }
  };
  
  // Inline editing state for script titles
  const [editingTitleId, setEditingTitleId] = useState<string | null>(null);
  const [editingTitleValue, setEditingTitleValue] = useState<string>('');

  // Script detail editor state
  const [isEditing, setIsEditing] = useState(false);
  const [editedContent, setEditedContent] = useState('');
  const [addToKbDropdownOpen, setAddToKbDropdownOpen] = useState(false);
  
  // Local state overlay for optimistic updates (title edits)
  const [titleOverrides, setTitleOverrides] = useState<Record<string, string>>({});
  
  // Mode selection - derived from Studio mode (kept for existing settings/cost logic)
  const sourceMode: 'generate' | 'rewrite' | 'chat' =
    studioMode === 'rewrite' ? 'rewrite' : studioMode === 'chat' ? 'chat' : 'generate';
  
  // KB Chat state (conversational interface)
  type ChatMessage = {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    sources_count?: number;
    cost_usd?: number;
    timestamp: Date;
    isStreaming?: boolean;  // For streaming UX effect
    streamedContent?: string;  // Partially streamed content
  };
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  // Removed: savedChatMessageIds - no longer using Save to KB feature
  
  // Generate from KB state (chat-style conversation)
  type GenerateMessage = {
    id: string;
    type: 'user_request' | 'refine_offer' | 'refined_prompt' | 'generating' | 'completed';
    content: string;
    metadata?: {
      original_query?: string;  // Pure semantic query for OpenSearch
      refined_prompt?: string;
      script_id?: string;
      script_title?: string;
      script_content?: string;
      word_count?: number;
      sources_count?: number;
      cost_usd?: number;
      llm_used?: string;
    };
    timestamp: Date;
    isStreaming?: boolean;  // For streaming UX effect
    streamedContent?: string;  // Partially streamed content
  };
  const [generateMessages, setGenerateMessages] = useState<GenerateMessage[]>([]);
  
  // Clarify Writing (Studio rewrite mode) state
  type ClarifyMessage = {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    timestamp: Date;
    isStreaming?: boolean;
    streamedContent?: string;
    // For assistant messages:
    wordCount?: number;
    costUsd?: number;
    contentItemId?: string; // For Save functionality
    llmUsed?: string;
  };
  const [clarifyMessages, setClarifyMessages] = useState<ClarifyMessage[]>([]);
  
  // Auto-scroll to bottom of chat when messages change
  useEffect(() => {
    if (studioChatScrollRef.current) {
      // Smooth scroll to bottom
      studioChatScrollRef.current.scrollTo({
        top: studioChatScrollRef.current.scrollHeight,
        behavior: 'smooth'
      });
    }
  }, [clarifyMessages, generateMessages, chatMessages]);
  
  // Clear handler for Studio modes - clears only current mode's messages
  const handleClearStudioChat = () => {
    if (studioMode === 'rewrite') {
      setClarifyMessages([]);
    } else if (studioMode === 'generate') {
      setGenerateMessages([]);
    } else if (studioMode === 'chat') {
      setChatMessages([]);
      // Removed: savedChatMessageIds clear - no longer using Save to KB feature
    }
    setStudioInput('');
    studioTextareaRef.current?.focus();
  };
  
  // Save chat insight to KB (Explore Ideas feedback loop)
  // TODO: Add admin role check when multi-user
  const handleCopyChatAnswer = (answer: string) => {
    navigator.clipboard.writeText(answer).then(() => {
      toast.success('Answer copied to clipboard');
    }).catch(() => {
      toast.error('Failed to copy to clipboard');
    });
  };
  
  // Streaming UX helper - simulates streaming for first N lines
  const simulateStreaming = async (
    messageId: string,
    fullContent: string,
    updateFn: (id: string, content: string, isComplete: boolean) => void,
    linesToStream: number = 12
  ) => {
    const lines = fullContent.split('\n');
    const streamLines = lines.slice(0, linesToStream);
    const remainingContent = lines.slice(linesToStream).join('\n');
    
    let currentContent = '';
    
    // Stream first N lines character by character (fast)
    for (let lineIdx = 0; lineIdx < streamLines.length; lineIdx++) {
      const line = streamLines[lineIdx];
      // Stream each line in chunks of ~10 characters for speed
      for (let i = 0; i < line.length; i += 10) {
        currentContent += line.slice(i, Math.min(i + 10, line.length));
        updateFn(messageId, currentContent, false);
        await new Promise(r => setTimeout(r, 15)); // 15ms per chunk
      }
      currentContent += '\n';
      updateFn(messageId, currentContent, false);
    }
    
    // Add remaining content instantly
    if (remainingContent) {
      currentContent += remainingContent;
    }
    
    // Mark as complete
    updateFn(messageId, currentContent.trim(), true);
  };

  const handleExecuteGeneration = async (prompt: string, originalQuery: string) => {
    if (!dropdownKbId) {
      toast.error('Please select a Knowledge Base first');
      return;
    }
    if (!prompt.trim() || isGenerating) return;

    setIsGenerating(true);
    const genMsgId = `gen-${Date.now()}`;

    setGenerateMessages(prev => [
      ...prev,
      {
        id: genMsgId,
        type: 'generating',
        content: 'Generating content...',
        isStreaming: true,
        timestamp: new Date(),
      },
    ]);

    try {
          const response = await fetch(COMPOSER_API_KEYS.contentGenerate, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          kb_id: dropdownKbId,
          // Pass the selected prompt directly. Backend will treat it as already-refined when refine_prompt=false.
          topic: prompt,
          // Keep semantic search aligned to the user's original intent.
          search_query: originalQuery || undefined,
          settings: {
            duration: kbGenerationSettings.scriptDuration || 7,
            style: kbGenerationSettings.speakingStyle?.[0] || 'Conversational',
            output_format: kbGenerationSettings.outputFormat || 'Single Script',
          },
          llm_model_id: kbGenerationSettings.llmModel || undefined,
          refine_prompt: false,
          tts_ready: kbGenerationSettings.ttsReady || false,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Generation failed');
      }

      const result = await response.json();
      const contentItem = result.content_item;

      await simulateStreaming(
        genMsgId,
        contentItem.content || '',
        (id, content, isComplete) => {
          setGenerateMessages(prev =>
            prev.map(msg =>
              msg.id === id
                ? {
                    ...msg,
                    type: isComplete ? 'completed' : 'generating',
                    streamedContent: content,
                    content: isComplete ? contentItem.content : msg.content,
                    isStreaming: !isComplete,
                    metadata: isComplete
                      ? {
                          script_id: contentItem.id,
                          script_title: contentItem.title,
                          script_content: contentItem.content,
                          word_count: contentItem.word_count,
                          sources_count: contentItem.sources_count,
                          cost_usd: contentItem.cost_usd || 0,
                          llm_used: contentItem.llm_used,
                          refined_prompt: result.refined_prompt || prompt,
                          original_query: originalQuery,
                        }
                      : undefined,
                  }
                : msg
            )
          );
        },
        20
      );

      mutate(COMPOSER_API_KEYS.contentList);
    } catch (error) {
      console.error('Execute generation failed:', error);
      toast.error(error instanceof Error ? error.message : 'Generation failed');
      // Remove the in-flight generating message
      setGenerateMessages(prev => prev.filter(m => m.id !== genMsgId));
    } finally {
      setIsGenerating(false);
    }
  };
  
  // Refs for auto-scrolling chat windows
  const generateMessagesEndRef = useRef<HTMLDivElement>(null);
  const chatMessagesEndRef = useRef<HTMLDivElement>(null);
  
  // Content library filters and pagination
  const [searchQuery, setSearchQuery] = useState('');
  const [contentTypeFilter, setContentTypeFilter] = useState<'all' | 'youtube' | 'documents' | 'audio' | 'video'>('all');
  const [channelFilter, setChannelFilter] = useState<string | null>(null); // YouTube channel filter
  const [sortBy, setSortBy] = useState<'newest' | 'oldest' | 'title-az' | 'title-za' | 'duration-longest' | 'duration-shortest'>('newest');
  const [pageSize, setPageSize] = useState(10); // Default: 10 items per page
  const [currentPage, setCurrentPage] = useState(1);
  
  // Generated Scripts pagination state (separate from Source Content)
  const [scriptsPageSize, setScriptsPageSize] = useState(10);
  const [scriptsCurrentPage, setScriptsCurrentPage] = useState(1);
  
  // Batch selection state (for YouTube queue management)
  const [selectedVideoIds, setSelectedVideoIds] = useState<Set<string>>(new Set());
  
  // System blacklist state (fetched from API)
  const [systemBlacklist, setSystemBlacklist] = useState<string[]>([]);
  
  // Script generation settings - Context-aware profiles (localStorage will override on mount)
  // Profile 1: KB Generation Settings (for 'generate' and 'explore' modes)
  // NOTE: llmModel defaults to '' and is set from API's default_model_id on load (see useEffect below)
  const [kbGenerationSettings, setKbGenerationSettings] = useState({
    scriptDuration: 3,  // Reasonable default for duration
    readingLevel: '',   // NO DEFAULT - user must select
    format: '',         // NO DEFAULT - user must select
    frameworks: [] as string[],
    llmModel: '',  // NO HARDCODE - populated from API's default_model_id (llm_models.json is source of truth)
    outputFormat: 'Single Script',     // Default format
    speakingStyle: ['Clear & Simple Language'] as string[],   // Default style
    contentFrameworks: [] as string[],  // NO DEFAULT - no Storytelling by default
    structureEnhancements: ['Paragraph structure', 'Fix grammar'] as string[],  // Default structure
    lengthPreference: 'Same' as 'Shorter' | 'Same' | 'Longer',  // Default length preference
    usePromptHelper: true,  // AI Prompt Helper ON by default - auto-refines prompts for better results
    ttsReady: false  // TTS-Ready output - uses contractions, strips markdown for spoken delivery
  });
  
  // Profile 2: Rewriter Settings (for 'rewrite' mode)
  // NOTE: llmModel defaults to '' and is set from API's default_model_id on load (see useEffect below)
  const [rewriterSettings, setRewriterSettings] = useState({
    scriptDuration: 7,  // Reasonable default for rewrite
    llmModel: '',  // NO HARDCODE - populated from API's default_model_id (llm_models.json is source of truth)
    outputFormat: 'Organize my thoughts',     // Default for rewriter
    speakingStyle: ['Clear & Simple Language'] as string[],   // Default style
    contentFrameworks: [] as string[],
    structureEnhancements: ['Paragraph structure', 'Fix grammar'] as string[],  // Default structure
    organizeRamblingThoughts: false,
    lengthPreference: 'Same' as 'Shorter' | 'Same' | 'Longer',  // Default length preference
    ttsReady: false  // TTS-Ready output - uses contractions, strips markdown for spoken delivery
  });
  
  // Active settings based on current mode (computed property)
  const settings = useMemo(() => {
    if (sourceMode === 'rewrite') {
      return rewriterSettings;
    } else {
      // Both 'generate' and 'explore' use KB Generation settings
      return kbGenerationSettings;
    }
  }, [sourceMode, kbGenerationSettings, rewriterSettings]);
  
  // Helper to update and persist settings (auto-routes to correct profile)
  const updateSettings = (updates: Partial<typeof settings>) => {
    console.log('[Settings] Updating:', updates);
    if (sourceMode === 'rewrite') {
      const newSettings = { ...rewriterSettings, ...updates };
      setRewriterSettings(newSettings);
      console.log('[Settings] New rewriter settings:', newSettings);
      if (typeof window !== 'undefined') {
        localStorage.setItem('composer_rewriter_settings', JSON.stringify(newSettings));
      }
    } else {
      const newSettings = { ...kbGenerationSettings, ...updates };
      setKbGenerationSettings(newSettings);
      console.log('[Settings] New KB gen settings:', newSettings);
      if (typeof window !== 'undefined') {
        localStorage.setItem('composer_kb_generation_settings', JSON.stringify(newSettings));
      }
    }
  };
  
  // API: Fetch knowledge bases from PostgreSQL (not RAGFlow)
  // This ensures dropdown uses PostgreSQL UUIDs, not RAGFlow dataset IDs
  // Force revalidation on mount and focus to always show fresh KB names
  const { data: kbData, error: kbError, isLoading: kbLoading } = useSWR(
    COMPOSER_API_KEYS.knowledgeBasesList, 
    fetcher,
    { revalidateOnMount: true, revalidateOnFocus: true, dedupingInterval: 0 }
  );
  const knowledgeBases = useMemo(() => kbData?.items || [], [kbData]);

  const selectedKbName = useMemo(() => {
    if (!selectedKbId) return null;
    const kb = knowledgeBases.find((k: any) => k.id === selectedKbId);
    return (kb?.display_name as string) || (kb?.name as string) || null;
  }, [knowledgeBases, selectedKbId]);
  
  // API: Fetch videos - all videos if no KB selected, filtered by KB if selected
  // When no KB selected: shows all videos across all KBs
  // When KB selected: shows only videos in that KB
  const { data: videosData, error: videosError, isLoading: videosLoading } = useSWR(
    selectedKbId 
      ? composerKbVideosKey(selectedKbId)
      : COMPOSER_API_KEYS.allVideosList, // Fetch all videos when no KB selected
    fetcher
  );
  
  // API: Fetch generated content in KB (ContentItem records with in_kb=True)
  // This is separate from videos - these are AI-generated scripts added to the KB
  const { data: kbGeneratedContentData } = useSWR(
    selectedKbId 
      ? composerKbGeneratedContentKey(selectedKbId)
      : null,
    fetcher
  );
  
  // Also fetch total count for "X of Y" display when filtered
  const { data: allVideosData } = useSWR(
    selectedKbId ? COMPOSER_API_KEYS.allVideosList : null, // Only fetch when KB is selected
    fetcher
  );
  
  // API: Fetch channels for dropdown (only when KB selected) - kept for potential KB-specific channel queries
  const { data: channelsData } = useSWR(
    selectedKbId ? composerYtChannelsKey(selectedKbId) : null,
    fetcher
  );
  // Note: Using uniqueChannels (derived from videosData) for channel filter instead of channels API
  void channelsData; // Silence unused warning - keeping API for potential future use
  
  // API: Fetch queue status (config-driven; can be overridden with NEXT_PUBLIC_QUEUE_POLL_MS)
  const { data: queueStatus } = useSWR(
    COMPOSER_API_KEYS.playlistQueueStatus,
    fetcher,
    swrPollingOptions('ytPlaylistsQueue')
  );
  
  // API: Fetch generated scripts from backend
  const { data: scriptsData, isLoading: scriptsLoading } = useSWR(
    COMPOSER_API_KEYS.contentList,
    fetcher
  );
  
  // API: Fetch available LLM models for content generation (Generate from KB mode)
  const { data: llmModelsData, isLoading: llmModelsLoading } = useSWR(
    COMPOSER_API_KEYS.llmContentGeneration,
    fetcher
  );
  
  // API: Fetch available LLM models for writing assist (Rewrite mode - formatting/grammar)
  const { data: writingAssistModelsData } = useSWR(
    COMPOSER_API_KEYS.llmWritingAssist,
    fetcher
  );
  
  // Set default LLM model from API's default_model_id (llm_models.json is source of truth)
  // LLM Model Selection: Each profile has its own default from its own API endpoint
  // - KB Generation: /llm/content-generation → default gemini-3-pro-preview (for content generation)
  // - Writing Assist: /llm/writing-assist → default claude-haiku-3.5 (for formatting/organizing)
  // FIX: Prevent cross-profile pollution from old localStorage or migration
  useEffect(() => {
    // KB Generation profile: Reset if stored model is Haiku (wrong profile's default)
    if (llmModelsData?.default_model_id) {
      const storedModel = kbGenerationSettings.llmModel;
      const isWrongProfileDefault = storedModel === 'claude-haiku-3.5'; // Haiku is Writing Assist default, not KB Gen
      
      if (!storedModel || isWrongProfileDefault) {
        console.log('[LLM] KB Generation: Setting to API default:', llmModelsData.default_model_id,
          '(was:', storedModel, isWrongProfileDefault ? '- wrong profile default)' : ')');
        setKbGenerationSettings(prev => ({ ...prev, llmModel: llmModelsData.default_model_id }));
      }
    }
    
    // Writing Assist profile: Reset if stored model is Gemini Pro (wrong profile's default)
    if (writingAssistModelsData?.default_model_id) {
      const storedModel = rewriterSettings.llmModel;
      const isWrongProfileDefault = storedModel === 'gemini-3-pro-preview'; // Gemini is KB Gen default, not Writing Assist
      
      if (!storedModel || isWrongProfileDefault) {
        console.log('[LLM] Writing Assist: Setting to API default:', writingAssistModelsData.default_model_id,
          '(was:', storedModel, isWrongProfileDefault ? '- wrong profile default)' : ')');
        setRewriterSettings(prev => ({ ...prev, llmModel: writingAssistModelsData.default_model_id }));
      }
    }
  }, [llmModelsData, writingAssistModelsData, kbGenerationSettings.llmModel, rewriterSettings.llmModel]);
  
  // Calculate total videos count - handle both API response formats
  const totalVideosCount = useMemo(() => {
    if (selectedKbId && allVideosData) {
      // When KB selected, show total from allVideosData
      const allArray = Array.isArray(allVideosData) ? allVideosData : (allVideosData.items || []);
      return allArray.length;
    } else if (videosData) {
      // When no KB selected, videosData IS the total
      const videoArray = Array.isArray(videosData) ? videosData : (videosData.items || []);
      return videoArray.length;
    }
    return 0;
  }, [selectedKbId, allVideosData, videosData]);

  // Auto-scroll chat windows when new messages arrive
  useEffect(() => {
    // Use setTimeout to ensure DOM has updated before scrolling
    setTimeout(() => {
      generateMessagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, 1000);
  }, [generateMessages]);
  
  useEffect(() => {
    // Use setTimeout to ensure DOM has updated before scrolling
    setTimeout(() => {
      chatMessagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, 1000);
  }, [chatMessages]);

  // Helper function to format duration
  const formatDuration = (seconds: number | null | undefined) => {
    if (!seconds) return '0:00';
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };
  
  // Content generation state
  const [isGenerating, setIsGenerating] = useState(false);
  
  // Transform API data to Script[] format
  const generatedScripts = useMemo(() => {
    if (!scriptsData?.items) return [];
    
    return scriptsData.items.map((item: any) => ({
      id: item.id,
      title: titleOverrides[item.id] || item.title || 'Untitled Script', // Apply title override if exists
      hook: item.hook || '',
      main_content: item.main_content || '',
      conclusion: item.conclusion || '',
      word_count: item.word_count || 0,
      frameworks_used: item.frameworks_used || [],
      cost_usd: item.cost_usd || 0,
      created_at: item.created_at || new Date().toISOString(),
      llm_used: item.llm_used || 'Unknown',
      content: item.content || `${item.hook || ''}\n\n${item.main_content || ''}\n\n${item.conclusion || ''}`,
      in_kb: item.in_kb ?? false,
      kb_id: item.kb_id ?? null,
    }));
  }, [scriptsData, titleOverrides]);

  const quickActionItems = useMemo(() => [
    {
      id: 'studio',
      label: 'Studio',
      icon: Wand2,
      tooltip: 'Copilot-style AI creation studio',
      action: () => setCurrentView('studio'),
      isActive: currentView === 'studio'
    },
    {
      id: 'generated-scripts',
      label: 'Generated Content',
      icon: BookText,
      count: generatedScripts.length,
      tooltip: 'Review every script you have generated',
      action: () => setCurrentView('generated-scripts'),
      isActive: currentView === 'generated-scripts' || currentView === 'script-detail'
    },
    {
      id: 'content-library',
      label: 'Source Content',
      icon: Library,
      count: totalVideosCount,
      tooltip: 'See every video, transcript, or upload in your library',
      action: () => {
        setCurrentView('content-library');
        setSelectedKbId(null);
        setCurrentPage(1);
      },
      isActive: currentView === 'content-library'
    },
    {
      id: 'kb-upload',
      label: 'Knowledge Bases',
      icon: Layers,
      tooltip: 'Add Audio, Video, Documents, or YouTube URLs',
      action: () => {
        setPreviousView(currentView); // Track where we came from
        setCurrentView('kb-upload');
      },
      isActive: currentView === 'kb-upload'
    }
  ], [
    currentView,
    generatedScripts.length,
    totalVideosCount,
    setCurrentView,
    setSelectedKbId,
    setCurrentPage,
    setPreviousView
  ]);

  // Legacy Home View removed (Create with AI).
  // Reference kept in: components/legacy/ComposerCreateWithAIViewLegacy.tsx

  // Script filters and sorting
  const [scriptSearchQuery, setScriptSearchQuery] = useState('');
  const [scriptLlmFilter, setScriptLlmFilter] = useState<string>('all');
  const [scriptSortBy, setScriptSortBy] = useState<
    'newest' | 'oldest' | 'title-az' | 'title-za' | 'wordcount-high' | 'wordcount-low'
  >('newest');

  const handleSaveTitle = async (scriptId: string, newTitle: string) => {
    try {
      // Optimistic update (UI remains responsive while backend saves)
      const trimmedTitle = newTitle.trim();
      setTitleOverrides(prev => ({ ...prev, [scriptId]: trimmedTitle }));
      setEditingTitleId(null);
      setEditingTitleValue('');

      const res = await fetch(composerContentTitleRoute(scriptId), {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: trimmedTitle })
      });

      if (!res.ok) throw new Error('Failed to update title');

      // Revalidate to get fresh data from backend
      await mutate(COMPOSER_API_KEYS.contentList);

      // Clear override once backend data is fresh
      setTitleOverrides(prev => {
        const next = { ...prev };
        delete next[scriptId];
        return next;
      });

      toast.success('Title updated successfully');
    } catch (error) {
      console.error('Error updating title:', error);
      toast.error('Failed to update title');

      // Rollback optimistic update on error
      setTitleOverrides(prev => {
        const next = { ...prev };
        delete next[scriptId];
        return next;
      });

      // Revalidate to restore correct state
      await mutate(COMPOSER_API_KEYS.contentList);
    }
  };
  
  // Helper function to get LLM provider info (gradient, full name)
  const getLlmInfo = (llmUsed: string) => {
    const lower = llmUsed.toLowerCase();
    if (lower.includes('gemini')) {
      return { 
        provider: 'Gemini', 
        shortName: 'GEM',
        gradient: 'bg-gradient-to-br from-blue-700 via-purple-600 to-indigo-700',
        fullName: llmUsed
      };
    } else if (lower.includes('gpt') || lower.includes('openai')) {
      return { 
        provider: 'GPT', 
        shortName: 'GPT',
        gradient: 'bg-gradient-to-br from-green-700 via-emerald-600 to-teal-700',
        fullName: llmUsed
      };
    } else if (lower.includes('claude') || lower.includes('anthropic')) {
      return { 
        provider: 'Claude', 
        shortName: 'CLD',
        gradient: 'bg-gradient-to-br from-orange-700 via-red-600 to-pink-700',
        fullName: llmUsed
      };
    }
    return { 
      provider: 'AI', 
      shortName: 'AI',
      gradient: 'bg-gradient-to-br from-gray-700 via-gray-600 to-gray-700',
      fullName: llmUsed
    };
  };
  
  // Helper function to render script thumbnail with LLM badge (matches renderThumbnail style)
  const renderScriptThumbnail = (script: any, size: 'small' | 'large' = 'small') => {
    const llmInfo = getLlmInfo(script.llm_used || 'AI');
    const isSmall = size === 'small';
    
    return (
      <div className={`relative ${isSmall ? 'w-24 h-14' : 'aspect-video'} rounded-lg overflow-hidden flex-shrink-0 flex items-center justify-center ${llmInfo.gradient} shadow-md`}>
        <div className={`font-black text-white tracking-wider ${isSmall ? 'text-[18px]' : 'text-[48px]'}`}>
          {llmInfo.shortName}
        </div>
      </div>
    );
  };
  
  // Helper function to render content thumbnail based on type
  const renderThumbnail = (video: any, size: 'small' | 'large' = 'small') => {
    const contentType = getContentType(video);
    const isSmall = size === 'small';
    
    // Only YouTube videos get clickable thumbnails with actual images
    if (contentType === 'youtube') {
      return (
        <a 
          href={`https://www.youtube.com/watch?v=${video.video_id}`}
          target="_blank"
          rel="noopener noreferrer"
          className={`relative ${isSmall ? 'w-24 h-14' : 'aspect-video'} rounded overflow-hidden bg-producer-bg-tertiary flex-shrink-0 block hover:opacity-80 transition-opacity`}
        >
          <img
            src={video.thumbnail}
            alt={video.title}
            className="w-full h-full object-cover"
          />
          {/* Duration overlay - only show in grid view (large size) */}
          {!isSmall && (
            <div className="absolute bottom-1 right-1 px-1.5 py-0.5 bg-black/80 text-white text-11 rounded">
              {video.duration}
            </div>
          )}
        </a>
      );
    }
    
    // NON-YOUTUBE: BIG TEXT ONLY, SOLID COLORS, NO ICONS
    const title = video.title || '';
    let extension = title.split('.').pop()?.toUpperCase() || 'FILE';
    
    // Normalize extensions to 3 characters
    if (extension === 'DOCX') extension = 'DOC';
    if (extension === 'MPEG') extension = 'MPG';
    
    // Get solid background color based on file type
    const getColor = () => {
      if (['PDF', 'DOC', 'DOCX', 'TXT', 'MD'].includes(extension)) return 'bg-blue-600';
      if (['MP3', 'WAV', 'FLAC', 'AAC', 'M4A', 'OGG', 'WMA'].includes(extension)) return 'bg-pink-600';
      if (['MP4', 'MOV', 'AVI', 'MKV', 'WEBM', 'FLV', 'WMV', 'MPEG', 'MPG'].includes(extension)) return 'bg-teal-600';
      return 'bg-gray-600';
    };
    
    return (
      <div className={`relative ${isSmall ? 'w-24 h-14' : 'aspect-video'} rounded-lg overflow-hidden flex-shrink-0 flex items-center justify-center ${getColor()} shadow-md`}>
        <div className={`font-black text-white tracking-wider ${isSmall ? 'text-[18px]' : 'text-[48px]'}`}>
          {extension}
        </div>
        {video.duration && video.duration !== '0:00' && (
          <div className={`absolute bottom-2 right-2 px-2 py-1 bg-black/90 text-white ${isSmall ? 'text-[12px]' : 'text-[15px]'} rounded font-bold`}>
            {video.duration}
          </div>
        )}
      </div>
    );
  };
  
  // Helper function to determine content type from source_format
  const getContentType = (video: any): 'youtube' | 'documents' | 'audio' | 'video' => {
    const sourceFormat = video.source_format;
    
    // Uploaded documents (PDF, DOCX, TXT, MD)
    if (sourceFormat === 'upload_document') {
      return 'documents';
    }
    
    // Uploaded audio/video files - differentiate by file extension
    if (sourceFormat === 'upload_audio') {
      // Extract file extension from title (e.g., "my-file.mp3" → "mp3")
      const title = video.title || '';
      const extension = title.split('.').pop()?.toLowerCase() || '';
      
      // Audio file extensions
      const audioExtensions = ['mp3', 'wav', 'flac', 'aac', 'm4a', 'ogg', 'wma'];
      if (audioExtensions.includes(extension)) {
        return 'audio';
      }
      
      // Video file extensions (MP4, MOV, AVI, MKV, WEBM, etc.)
      const videoExtensions = ['mp4', 'mov', 'avi', 'mkv', 'webm', 'flv', 'wmv', 'mpeg', 'mpg', '3gp'];
      if (videoExtensions.includes(extension)) {
        return 'video';
      }
      
      // Default to video if extension unknown (most uploads are video)
      return 'video';
    }
    
    // YouTube videos - check for YouTube video ID pattern (11 chars: a-zA-Z0-9_-)
    // Examples: hif0OcncVn8, dQw4w9WgXcQ
    const youtubeIdPattern = /^[a-zA-Z0-9_-]{11}$/;
    if (youtubeIdPattern.test(video.video_id) || sourceFormat === 'vtt' || sourceFormat === 'json3' || sourceFormat === 'whisper') {
      return 'youtube';
    }
    
    // Default fallback for other video types
    return 'video';
  };
  
  // Transform backend video data to UI format with filtering and sorting
  const videos = useMemo(() => {
    if (!videosData) return [];
    
    // Normalize API response - handle both array and { items: [] } format
    const videoArray = Array.isArray(videosData) ? videosData : (videosData.items || []);
    
    const getChannelLabel = (video: any): string => {
      const channel = video.channel_name || video.channel;
      if (channel) return channel;

      const sourceFormat: string | undefined = video.source_format;
      if (sourceFormat && sourceFormat.startsWith('upload_')) {
        return 'Uploaded';
      }

      return 'Unknown';
    };

    let filtered = videoArray.map((video: any) => ({
      id: video.video_id,
      video_id: video.video_id,
      title: video.title || 'Untitled',
      channel: getChannelLabel(video),
      duration: formatDuration(video.duration_seconds),
      duration_seconds: video.duration_seconds || 0,
      thumbnail: video.thumbnail || `https://i.ytimg.com/vi/${video.video_id}/mqdefault.jpg`,
      // KB view: 'added_at' (when added to KB)
      // Content Library: 'first_ingested_at' (when first added to system)
      created_at: video.added_at || video.first_ingested_at || new Date().toISOString(),
      uploaded_to_ragflow: video.uploaded_to_ragflow || false,
      source_format: video.source_format, // CRITICAL: Pass through for content type detection
      content_type: getContentType(video), // Derive from source_format and video_id pattern
      // YT Playlist status fields (from API - only for YouTube videos)
      yt_status: video.yt_status || null,
      yt_queue_position: video.yt_queue_position || null,
      yt_failed_reason: video.yt_failed_reason || null,
      yt_transcript_status: video.yt_transcript_status || null,
    }));
    
    // Apply search filter
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter((v: any) => 
        v.title.toLowerCase().includes(query) || 
        v.video_id.toLowerCase().includes(query) ||
        v.channel.toLowerCase().includes(query)
      );
    }
    
    // Apply content type filter
    if (contentTypeFilter !== 'all') {
      filtered = filtered.filter((v: any) => v.content_type === contentTypeFilter);
    }
    
    // Apply channel filter (YouTube videos only)
    if (channelFilter) {
      filtered = filtered.filter((v: any) => v.channel === channelFilter);
    }
    
    // Apply sorting
    filtered.sort((a: any, b: any) => {
      switch (sortBy) {
        case 'newest':
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
        case 'oldest':
          return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
        case 'title-az': {
          // Remove emojis and extra whitespace for sorting
          const cleanA = a.title.replace(/[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}\u{1F900}-\u{1F9FF}\u{1FA00}-\u{1FA6F}\u{1FA70}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE00}-\u{FE0F}\u{1F1E0}-\u{1F1FF}]/gu, '').trim();
          const cleanB = b.title.replace(/[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}\u{1F900}-\u{1F9FF}\u{1FA00}-\u{1FA6F}\u{1FA70}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE00}-\u{FE0F}\u{1F1E0}-\u{1F1FF}]/gu, '').trim();
          return cleanA.localeCompare(cleanB);
        }
        case 'title-za': {
          // Remove emojis and extra whitespace for sorting
          const cleanA = a.title.replace(/[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}\u{1F900}-\u{1F9FF}\u{1FA00}-\u{1FA6F}\u{1FA70}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE00}-\u{FE0F}\u{1F1E0}-\u{1F1FF}]/gu, '').trim();
          const cleanB = b.title.replace(/[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}\u{1F900}-\u{1F9FF}\u{1FA00}-\u{1FA6F}\u{1FA70}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE00}-\u{FE0F}\u{1F1E0}-\u{1F1FF}]/gu, '').trim();
          return cleanB.localeCompare(cleanA);
        }
        case 'duration-longest':
          return b.duration_seconds - a.duration_seconds;
        case 'duration-shortest':
          return a.duration_seconds - b.duration_seconds;
        default:
          return 0;
      }
    });
    
    return filtered;
  }, [videosData, searchQuery, contentTypeFilter, channelFilter, sortBy]);
  
  // Derive unique channels from videos data for channel filter dropdown
  const uniqueChannels = useMemo(() => {
    if (!videosData) return [];
    const videoArray = Array.isArray(videosData) ? videosData : (videosData.items || []);
    
    // Only include YouTube videos (those with video_id pattern)
    const ytVideos = videoArray.filter((v: any) => 
      v.video_id && v.video_id.length === 11 && !v.video_id.includes('/')
    );
    
    // Group by channel and count
    const channelCounts: Record<string, number> = {};
    ytVideos.forEach((v: any) => {
      const channel = v.channel_name || v.channel || 'Unknown';
      channelCounts[channel] = (channelCounts[channel] || 0) + 1;
    });
    
    // Convert to array and sort by count descending
    return Object.entries(channelCounts)
      .map(([name, count]) => ({ channel_name: name, video_count: count }))
      .sort((a, b) => b.video_count - a.video_count);
  }, [videosData]);
  
  // Filter and sort generated scripts
  const filteredAndSortedScripts = useMemo(() => {
    let filtered = [...generatedScripts];
    
    // Apply search filter (search in title and content)
    if (scriptSearchQuery.trim()) {
      const query = scriptSearchQuery.toLowerCase();
      filtered = filtered.filter(script => 
        script.title.toLowerCase().includes(query) ||
        (script.hook + script.main_content + script.conclusion).toLowerCase().includes(query)
      );
    }
    
    // Apply LLM model filter
    if (scriptLlmFilter !== 'all') {
      filtered = filtered.filter(script => 
        script.llm_used?.toLowerCase().includes(scriptLlmFilter.toLowerCase())
      );
    }
    
    // Apply sorting
    filtered.sort((a, b) => {
      switch (scriptSortBy) {
        case 'newest':
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
        case 'oldest':
          return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
        case 'title-az':
          return a.title.localeCompare(b.title);
        case 'title-za':
          return b.title.localeCompare(a.title);
        case 'wordcount-high':
          return b.word_count - a.word_count;
        case 'wordcount-low':
          return a.word_count - b.word_count;
        default:
          return 0;
      }
    });
    
    return filtered;
  }, [generatedScripts, scriptSearchQuery, scriptLlmFilter, scriptSortBy]);
  
  // Pagination for scripts
  const scriptsTotalPages = Math.ceil(filteredAndSortedScripts.length / scriptsPageSize);
  const paginatedScripts = useMemo(() => {
    const startIndex = (scriptsCurrentPage - 1) * scriptsPageSize;
    const endIndex = startIndex + scriptsPageSize;
    return filteredAndSortedScripts.slice(startIndex, endIndex);
  }, [filteredAndSortedScripts, scriptsPageSize, scriptsCurrentPage]);
  
  // Reset to page 1 when filters change
  useEffect(() => {
    setScriptsCurrentPage(1);
  }, [scriptSearchQuery, scriptLlmFilter, scriptSortBy]);
  
  // Extract available LLM models from scripts
  const availableLlmModels = useMemo(() => {
    const models = new Set<string>();
    generatedScripts.forEach(script => {
      if (script.llm_used) {
        models.add(script.llm_used);
      }
    });
    return Array.from(models).sort();
  }, [generatedScripts]);
  
  // Batch selection helpers (for YouTube queue)
  const toggleVideoSelection = (videoId: string) => {
    setSelectedVideoIds(prev => {
      const next = new Set(prev);
      if (next.has(videoId)) {
        next.delete(videoId);
      } else {
        next.add(videoId);
      }
      return next;
    });
  };
  
  const toggleSelectAll = () => {
    if (selectedVideoIds.size === videos.length) {
      setSelectedVideoIds(new Set()); // Deselect all
    } else {
      setSelectedVideoIds(new Set(videos.map(v => v.video_id))); // Select all
    }
  };
  
  const clearSelection = () => setSelectedVideoIds(new Set());
  
  // Filter selected videos to only those NOT already in KB (yt_status !== 'in_kb')
  const queueableVideos = useMemo(() => {
    return Array.from(selectedVideoIds)
      .map(id => videos.find(v => v.video_id === id))
      .filter(v => v && v.yt_status !== 'in_kb'); // Can't queue videos already in KB
  }, [selectedVideoIds, videos]);
  
  // Calculate available queue slots
  const availableSlots = queueStatus?.available_slots || 0;
  const canQueue = queueableVideos.length > 0 && availableSlots > 0;
  
  // Batch queue handler
  const handleBatchQueue = async () => {
    if (!selectedKbId || queueableVideos.length === 0) return;
    
    try {
      const videoIds = queueableVideos.map(v => v!.video_id);
      const response = await fetch(COMPOSER_API_KEYS.playlistBatchQueue, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_ids: videoIds,
          kb_id: selectedKbId
        })
      });
      
      if (!response.ok) {
        const error = await response.json();
        toast.error(`Failed to queue videos: ${error.message || 'Unknown error'}`);
        return;
      }
      
      const result = await response.json();
      toast.success(`Queued ${result.queued_count} video(s)! ${result.skipped_count} skipped.`);
      
      // Clear selection and refresh data
      clearSelection();
      mutate(COMPOSER_API_KEYS.playlistQueueStatus); // Refresh queue counter
      mutate(selectedKbId ? composerKbVideosKey(selectedKbId) : null); // Refresh videos
    } catch (err) {
      console.error('Batch queue error:', err);
      toast.error('Failed to queue videos. Please try again.');
    }
  };
  
  // Calculate cost estimates based on selected KB content
  const costEstimates = useMemo(() => {
    // Get selected model pricing from API data (costs per 1K tokens now)
    const selectedModel = llmModelsData?.models?.find((m: any) => m.id === settings.llmModel);
    const inputPricePerThousand = selectedModel?.cost_per_1k_input || 0.00125; // Default to Gemini 2.5 Pro
    const outputPricePerThousand = selectedModel?.cost_per_1k_output || 0.01;
    
    // For Rewrite mode (no KB), estimate based on input text length
    if (sourceMode === 'rewrite') {
      const inputChars = studioInput.length;
      const estimatedInputTokens = Math.round(inputChars / 1.33) || 1000; // Default 1K if empty
      const estimatedOutputTokens = Math.round(settings.scriptDuration * 200);
      const totalTokens = estimatedInputTokens + estimatedOutputTokens;
      
      const inputCost = (estimatedInputTokens / 1_000) * inputPricePerThousand;
      const outputCost = (estimatedOutputTokens / 1_000) * outputPricePerThousand;
      const totalCost = inputCost + outputCost;
      const timeSeconds = Math.round(totalTokens / 20);
      
      return {
        tokens: totalTokens,
        cost: totalCost,
        timeSeconds: timeSeconds,
        videoCount: 0,
        totalMinutes: 0,
        inputTokens: estimatedInputTokens,
        outputTokens: estimatedOutputTokens
      };
    }
    
    // Generate/Explore modes - KB required
    if (!selectedKbId || !videosData) {
      return { 
        tokens: 0, 
        cost: 0, 
        timeSeconds: 0,
        videoCount: 0,
        totalMinutes: 0,
        inputTokens: 0,
        outputTokens: 0
      };
    }
    
    // Get videos from selected KB
    const kbVideos = Array.isArray(videosData) ? videosData : (videosData.items || []);
    
    // Calculate total duration in minutes
    const totalMinutes = kbVideos.reduce((sum: number, v: any) => sum + ((v.duration_seconds || 0) / 60), 0);
    
    // Estimate tokens: ~750 chars per minute of video content
    const estimatedChars = totalMinutes * 750;
    const estimatedInputTokens = Math.round(estimatedChars / 1.33);
    
    // Output tokens based on target script duration (~200 tokens per minute)
    const estimatedOutputTokens = Math.round(settings.scriptDuration * 200);
    const totalTokens = estimatedInputTokens + estimatedOutputTokens;
    
    // Use selected model pricing (per 1K tokens)
    const inputCost = (estimatedInputTokens / 1_000) * inputPricePerThousand;
    const outputCost = (estimatedOutputTokens / 1_000) * outputPricePerThousand;
    const totalCost = inputCost + outputCost;
    
    // Estimate generation time: ~20 tokens per second
    const timeSeconds = Math.round(totalTokens / 20);
    
    return {
      tokens: totalTokens,
      cost: totalCost,
      timeSeconds: timeSeconds,
      videoCount: kbVideos.length,
      totalMinutes: Math.round(totalMinutes),
      inputTokens: estimatedInputTokens,
      outputTokens: estimatedOutputTokens
    };
  }, [selectedKbId, videosData, settings.scriptDuration, settings.llmModel, llmModelsData, sourceMode, studioInput.length]);
  
  // Apply pagination to videos
  const { paginatedVideos, totalPages, totalFilteredCount } = useMemo(() => {
    const totalFilteredCount = videos.length;
    const totalPages = Math.ceil(totalFilteredCount / pageSize);
    const startIndex = (currentPage - 1) * pageSize;
    const endIndex = startIndex + pageSize;
    const paginatedVideos = videos.slice(startIndex, endIndex);
    
    return { paginatedVideos, totalPages, totalFilteredCount };
  }, [videos, pageSize, currentPage]);
  
  // Reset to page 1 when filters change
  useEffect(() => {
    setCurrentPage(1);
  }, [searchQuery, contentTypeFilter, sortBy, selectedKbId]);
  
  // Don't auto-select KB - let user choose or show all videos
  // (Removed auto-selection logic)

  // Detect client-side mount to handle responsive defaults and load settings
  useEffect(() => {
    setIsMounted(true);
    
    // On mobile, start with sidebar collapsed (icon-only mode is still visible on desktop)
    if (window.innerWidth < 1201) {
      setSidebarExpanded(false);
    }
    
    // Load settings profiles from localStorage (client-only to avoid hydration mismatch)
    try {
      // Load KB Generation settings - MERGE with defaults to preserve new fields
      const kbGenStored = localStorage.getItem('composer_kb_generation_settings');
      if (kbGenStored) {
        const stored = JSON.parse(kbGenStored);
        // Merge stored values with defaults (stored values override, but new defaults are preserved)
        setKbGenerationSettings(prev => ({ ...prev, ...stored, usePromptHelper: stored.usePromptHelper ?? true }));
      }
      
      // Load Rewriter settings
      const rewriterStored = localStorage.getItem('composer_rewriter_settings');
      if (rewriterStored) {
        setRewriterSettings(JSON.parse(rewriterStored));
      }
      
      // MIGRATION: Load old unified settings if they exist (backwards compatibility)
      const oldSettings = localStorage.getItem('composer_user_settings');
      if (oldSettings && !kbGenStored && !rewriterStored) {
        const parsed = JSON.parse(oldSettings);
        setKbGenerationSettings(parsed);
        setRewriterSettings(parsed);
        // Clean up old storage
        localStorage.removeItem('composer_user_settings');
      }
    } catch (e) {
      console.error('Failed to load settings from localStorage:', e);
    }
    
    // Fetch system blacklist via Next.js API proxy (avoids CORS in browser)
    // Note: The generic proxy is mounted at /api/[...path] and maps /api/<path> → backend /<path>.
    // Requests route through Next.js /api/* proxy.
    fetch(COMPOSER_API_KEYS.systemReloadBlacklist, { method: 'POST' })
      .then(res => res.json())
      .then(data => {
        if (data.success && data.terms) {
          setSystemBlacklist(data.terms);
        }
      })
      .catch(err => console.error('Failed to load blacklist:', err));
  }, [setSidebarExpanded]);

  // NOTE: Sidebar states are now persisted individually via useLocalStorage.
  // The Simple/Advanced toggle handles sidebar sync at click time (not via effect).
  // This prevents the hydration bug where localStorage load would override user's manual sidebar state.

  // ESC key handler - return to scripts view
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && currentView !== 'generated-scripts') {
        setCurrentView('generated-scripts');
        setSelectedScriptId(null);
      }
    };
    
    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [currentView, setCurrentView, setSelectedScriptId]);

  // Show loading skeleton until hydration is complete to prevent flash of unstyled content
  if (!isMounted) {
    return (
      <div className="min-h-screen bg-producer-bg-primary flex items-center justify-center">
        <div className="animate-pulse flex flex-col items-center gap-4">
          <div className="w-12 h-12 rounded-full bg-producer-bg-tertiary"></div>
          <div className="h-4 w-32 rounded bg-producer-bg-tertiary"></div>
        </div>
      </div>
    );
  }

  return (
    <>
      <StudioChrome
        appLabel="Composer"
        currentAppId={COMPOSER_APP_ID}
        apps={STUDIO_APPS}
        left={(
          <ComposerLeftSidebar
            chromeManaged
            isMounted={isMounted}
            sidebarExpanded={effectiveLeftExpanded}
            setSidebarExpanded={setSidebarExpanded}
            quickActionItems={quickActionItems}
            kbLoading={kbLoading}
            kbError={kbError}
            knowledgeBases={knowledgeBases}
            selectedKbId={selectedKbId}
            setSelectedKbId={setSelectedKbId}
            setCurrentView={setCurrentView}
          />
        )}
        right={(
          <>
            {/* 1. SCRIPT SETTINGS */}
            <div className="mb-5">
              <div className="text-10 font-bold uppercase tracking-wider mb-2.5 text-producer-text-muted">
                Script Settings
              </div>
              <div className="border border-producer-border rounded-lg p-3">
                {sourceMode !== 'rewrite' && (
                  <>
                    <div className="flex justify-between items-center py-2 text-12 border-b border-producer-border">
                      <span className="text-producer-text-muted">Language Level</span>
                      <span className="font-bold text-14 text-producer-text-primary" suppressHydrationWarning>{
                        (() => {
                          const languageOptions = ['Clear & Simple Language', 'College Level', 'Educational'];
                          const selected = (kbGenerationSettings.speakingStyle || []).find(s => languageOptions.includes(s));
                          return selected || 'Not selected';
                        })()
                      }</span>
                    </div>
                    <div className="flex justify-between items-center py-2 text-12">
                      <span className="text-producer-text-muted">Format</span>
                      <span className="font-bold text-14 text-producer-text-primary" suppressHydrationWarning>{kbGenerationSettings.format}</span>
                    </div>
                  </>
                )}
                {sourceMode === 'rewrite' && (
                  <div className="flex justify-between items-center py-2 text-12">
                    <span className="text-producer-text-muted">Mode</span>
                    <span className="font-bold text-14 text-purple-400" suppressHydrationWarning>Writing Assist</span>
                  </div>
                )}
              </div>
            </div>

            {/* 2. ADJUST YOUR SCRIPT */}
            <ComposerRightSidebarAdjustYourScriptCard
              scriptDurationMinutes={settings.scriptDuration}
              onChangeScriptDurationMinutes={(minutes) => updateSettings({ scriptDuration: minutes })}
            />

            {/* 3. COST BREAKDOWN */}
            <ComposerRightSidebarCostBreakdownCard
              selectedKbId={selectedKbId}
              inputTokens={costEstimates.inputTokens}
              outputTokens={costEstimates.outputTokens}
              totalCostUsd={costEstimates.cost}
              footerLabel="Using GPT-4.1 mini"
            />

            {/* 4. KNOWLEDGE BASE */}
            <ComposerRightSidebarKnowledgeBaseCard
              selectedKbId={selectedKbId}
              knowledgeBases={knowledgeBases}
              videoCount={costEstimates.videoCount}
              totalMinutes={costEstimates.totalMinutes}
            />
          </>
        )}
        headerActions={
          queueStatus ? (
            <button
              type="button"
              className="w-10 h-10 bg-producer-card border border-producer-border rounded-full flex items-center justify-center hover:bg-producer-hover transition-all text-11 font-semibold text-producer-text-primary"
              title={`${queueStatus.current_count} videos in download queue out of ${queueStatus.max_size} total capacity. ${queueStatus.available_slots} slots available.`}
            >
              {queueStatus.current_count}/{queueStatus.max_size}
            </button>
          ) : null
        }
        simpleView={simpleView}
        onSimpleViewChange={setSimpleView}
        leftExpanded={effectiveLeftExpanded}
        onLeftExpandedChange={setSidebarExpanded}
        rightExpanded={effectiveRightExpanded}
        onRightExpandedChange={setRightSidebarExpanded}
        storageKeys={COMPOSER_CHROME_STORAGE_KEYS}
        profileActive={currentView === 'profile'}
        onProfileClick={() => {
          if (currentView === 'profile') {
            setCurrentView(previousView);
            return;
          }
          setPreviousView(currentView);
          setCurrentView('profile');
        }}
        leftBodyClassName="py-4 flex-1 flex flex-col overflow-hidden bg-[#0E111B]"
        rightBodyClassName="flex-1 overflow-auto p-5 pt-0"
      >

          {/* Studio View - Copilot-style AI Creation Interface */}
          {currentView === 'studio' && (() => {
            return (
              <ComposerStudioView
                studioMode={studioMode}
                setStudioMode={setStudioMode}
                simpleView={simpleView}
                clarifyMessages={clarifyMessages}
                chatMessages={chatMessages}
                generateMessages={generateMessages}

                studioInput={studioInput}
                setStudioInput={setStudioInput}
                studioIsSubmitting={studioIsSubmitting}
                isGenerating={isGenerating}
                modeDropdownOpen={modeDropdownOpen}
                setModeDropdownOpen={setModeDropdownOpen}
                dropdownKbId={dropdownKbId}
                knowledgeBases={knowledgeBases}
                studioTextareaRef={studioTextareaRef}
                studioChatScrollRef={studioChatScrollRef}
                autoResizeTextarea={autoResizeTextarea}
                setKbSelectorOpen={setKbSelectorOpen}
                setSettingsOverlayOpen={setSettingsOverlayOpen}
                handleStudioSubmit={handleStudioSubmit}
                handleClearStudioChat={handleClearStudioChat}
                handleExecuteGeneration={handleExecuteGeneration}
                handleCopyChatAnswer={handleCopyChatAnswer}
                setPreviousView={setPreviousView}
                setCurrentView={setCurrentView}
                setSelectedScriptId={setSelectedScriptId}
                mutateContentList={mutate}
                toast={toast}
                writingAssistModelsData={writingAssistModelsData}
                llmModelsData={llmModelsData}
                kbGenerationSettings={kbGenerationSettings}
                rewriterSettings={rewriterSettings}
              />
            );
          })()}
          {/* Legacy Home View (Create with AI) retired. Kept for rollback in components/legacy/ComposerCreateWithAIViewLegacy.tsx */}

          {/* Generated Scripts View - Shows only scripts list with filters */}
          {currentView === 'generated-scripts' && (
            <ComposerGeneratedScriptsView
              scriptSearchQuery={scriptSearchQuery}
              setScriptSearchQuery={setScriptSearchQuery}
              scriptLlmFilter={scriptLlmFilter}
              setScriptLlmFilter={setScriptLlmFilter}
              availableLlmModels={availableLlmModels}
              scriptSortBy={scriptSortBy}
              setScriptSortBy={setScriptSortBy}
              contentLibraryView={contentLibraryView}
              setContentLibraryView={setContentLibraryView}
              gridColumns={gridColumns}
              setGridColumns={setGridColumns}
              paginatedScripts={paginatedScripts}
              filteredAndSortedScripts={filteredAndSortedScripts}
              generatedScripts={generatedScripts}
              scriptsLoading={scriptsLoading}
              scriptsPageSize={scriptsPageSize}
              setScriptsPageSize={setScriptsPageSize}
              scriptsCurrentPage={scriptsCurrentPage}
              setScriptsCurrentPage={setScriptsCurrentPage}
              scriptsTotalPages={scriptsTotalPages}
              editingTitleId={editingTitleId}
              editingTitleValue={editingTitleValue}
              setEditingTitleId={setEditingTitleId}
              setEditingTitleValue={setEditingTitleValue}
              handleSaveTitle={handleSaveTitle}
              formatTimestamp={formatTimestamp}
              renderScriptThumbnail={renderScriptThumbnail}
              setSelectedScriptId={setSelectedScriptId}
              setCurrentView={setCurrentView}
              API_BASE_URL={API_BASE_URL}
              mutateContentList={mutate}
              toast={toast}
              selectedKbId={selectedKbId}
              kbGeneratedContentData={kbGeneratedContentData}
            />
          )}

          {/* Content Library View */}
          {currentView === 'content-library' && (
            <ComposerSourceContentView
              searchQuery={searchQuery}
              setSearchQuery={setSearchQuery}
              contentTypeFilter={contentTypeFilter}
              setContentTypeFilter={setContentTypeFilter}
              uniqueChannels={uniqueChannels}
              channelFilter={channelFilter}
              setChannelFilter={setChannelFilter}
              sortBy={sortBy}
              setSortBy={setSortBy}
              contentLibraryView={contentLibraryView}
              setContentLibraryView={setContentLibraryView}
              gridColumns={gridColumns}
              setGridColumns={setGridColumns}
              videosLoading={videosLoading}
              videosError={videosError}
              videos={videos}
              paginatedVideos={paginatedVideos}
              totalFilteredCount={totalFilteredCount}
              totalVideosCount={totalVideosCount}
              selectedKbId={selectedKbId}
              selectedKbName={selectedKbName}
              pageSize={pageSize}
              setPageSize={setPageSize}
              selectedVideoIds={selectedVideoIds}
              toggleSelectAll={toggleSelectAll}
              toggleVideoSelection={toggleVideoSelection}
              clearSelection={clearSelection}
              handleBatchQueue={handleBatchQueue}
              canQueue={canQueue}
              queueableVideosCount={queueableVideos.length}
              availableSlots={availableSlots}
              renderThumbnail={renderThumbnail}
              stripEmojis={stripEmojis}
              formatTimestamp={formatTimestamp}
              onOpenTranscriptEditor={(videoId) => {
                setSelectedVideoId(videoId);
                setCurrentView('transcript-editor');
              }}
              apiBaseUrl="/api"
              mutate={mutate}
              totalPages={totalPages}
              currentPage={currentPage}
              setCurrentPage={setCurrentPage}
              kbGeneratedContentData={kbGeneratedContentData}
              onOpenScriptDetail={(scriptId) => {
                setSelectedScriptId(scriptId);
                setCurrentView('script-detail');
              }}
            />
          )}

          {/* Script Detail View */}
          {currentView === 'script-detail' && selectedScriptId && (() => {
            const script = generatedScripts.find(s => s.id === selectedScriptId);
            
            // Show loading indicator while script data is being fetched
            if (!script) {
              return (
                <div className="flex items-center justify-center h-96">
                  <div className="text-center">
                    <div className="flex items-center gap-2 text-18 text-producer-text-muted mb-4">
                      <span className="animate-pulse">●</span>
                      <span className={`animate-pulse ${styles.pulseDelay200}`}>●</span>
                      <span className={`animate-pulse ${styles.pulseDelay400}`}>●</span>
                    </div>
                    <div className="text-14 text-producer-text-muted">
                      Loading script...
                    </div>
                  </div>
                </div>
              );
            }
            
            // Get LLM provider info (gradient, full name)
            const llmInfo = script.llm_used ? getLlmInfo(script.llm_used) : {
              provider: 'AI',
              shortName: 'AI',
              gradient: 'bg-gradient-to-br from-gray-700 via-gray-600 to-gray-700',
              fullName: 'Unknown'
            };
            
            // Combine all content sections for editing
            const fullContent = script.content || `${script.hook}\n\n${script.main_content}\n\n${script.conclusion}`;

            return (
              <div className="space-y-4">
                {/* Header section - LLM thumbnail and metadata */}
                <div className="rounded-xl p-5 border border-producer-border bg-producer-card">
                  <div className="flex items-start gap-4">
                    {/* LLM Thumbnail - Large gradient with full provider name */}
                    <div 
                      className={`relative w-40 aspect-video rounded-lg overflow-hidden flex-shrink-0 flex items-center justify-center ${llmInfo.gradient} shadow-lg`}
                      title={llmInfo.fullName}
                    >
                      <div className="text-[42px] font-black text-white tracking-widest drop-shadow-2xl">
                        {llmInfo.shortName}
                      </div>
                    </div>
                    
                    {/* Title and metadata */}
                    <div className="flex-1 min-w-0">
                      {editingTitleId === script.id ? (
                        /* EDITING MODE - Title */
                        <div className="flex items-center gap-2 mb-2">
                          <input
                            type="text"
                            value={editingTitleValue}
                            onChange={(e) => setEditingTitleValue(e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') {
                                handleSaveTitle(script.id, editingTitleValue);
                              } else if (e.key === 'Escape') {
                                setEditingTitleId(null);
                                setEditingTitleValue('');
                              }
                            }}
                            className="flex-1 px-3 py-2 text-18 font-bold bg-producer-bg-secondary border-2 border-blue-500 rounded-lg text-producer-text-primary focus:outline-none focus:ring-2 focus:ring-blue-500"
                            autoFocus
                          />
                          <button
                            onClick={() => handleSaveTitle(script.id, editingTitleValue)}
                            className="px-3 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg transition-colors"
                            title="Save (Enter)"
                          >
                            <Check size={18} />
                          </button>
                          <button
                            onClick={() => {
                              setEditingTitleId(null);
                              setEditingTitleValue('');
                            }}
                            className="px-3 py-2 bg-red-500 hover:bg-red-600 text-white rounded-lg transition-colors"
                            title="Cancel (Esc)"
                          >
                            <X size={18} />
                          </button>
                        </div>
                      ) : (
                        /* DISPLAY MODE - Title with Edit Button */
                        <div className="flex items-center gap-3 mb-2 group/title-detail">
                          <h2 className="text-18 font-bold text-producer-text-primary flex-1">
                            {script.title}
                          </h2>
                          <button
                            onClick={() => {
                              setEditingTitleId(script.id);
                              setEditingTitleValue(script.title);
                            }}
                            className="px-3 py-1.5 bg-blue-500/20 hover:bg-blue-500/30 text-blue-400 rounded-lg transition-colors flex items-center gap-2 text-13 font-semibold"
                            title="Edit title"
                          >
                            <Pencil size={14} />
                            Edit Title
                          </button>
                        </div>
                      )}
                      <div className="flex items-center gap-2 mb-2">
                        <span className="px-2 py-1 rounded bg-blue-500 text-white text-11 font-semibold">
                          {llmInfo.fullName}
                        </span>
                        <span className="text-11 text-producer-text-muted">
                          {formatTimestamp(script.created_at)}
                        </span>
                      </div>
                      <button
                        onClick={() => setCurrentView('generated-scripts')}
                        className="text-12 text-blue-400 hover:text-blue-300 font-semibold"
                      >
                        ← Back to Generated Content
                      </button>
                    </div>
                  </div>
                </div>

                {/* Quick stats banner */}
                <div className="rounded-lg p-4 border border-producer-border bg-producer-card">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="text-center">
                      <div className="text-24 font-bold text-blue-400 mb-1">
                        {script.word_count}
                      </div>
                      <div className="text-11 uppercase tracking-wide text-producer-text-muted">
                        Words
                      </div>
                    </div>
                    <div className="text-center">
                      <div className="text-24 font-bold text-green-400 mb-1">
                        {script.frameworks_used.length}
                      </div>
                      <div className="text-11 uppercase tracking-wide text-producer-text-muted">
                        Frameworks
                      </div>
                    </div>
                    <div className="text-center">
                      <div className="text-24 font-bold text-orange-400 mb-1">
                        ${script.cost_usd.toFixed(5)}
                      </div>
                      <div className="text-11 uppercase tracking-wide text-producer-text-muted">
                        Cost
                      </div>
                    </div>
                    <div className="text-center">
                      <div className="text-24 font-bold text-purple-400 mb-1">
                        {Math.ceil(script.word_count / 200)}:30
                      </div>
                      <div className="text-11 uppercase tracking-wide text-producer-text-muted">
                        Read Time
                      </div>
                    </div>
                  </div>
                </div>

                {/* Generated Content Section with Icon Toolbar */}
                <div className="rounded-xl border border-producer-border bg-producer-card">
                  <div className="flex items-center justify-between p-5 border-b border-producer-border">
                    <div className="text-13 uppercase tracking-wider font-bold text-producer-text-secondary">
                      Generated Content
                    </div>
                    
                    {/* Icon Toolbar */}
                    <div className="flex items-center gap-3">
                      {/* View/Edit Mode Icons */}
                      <button 
                        onClick={() => {
                          setEditedContent('');
                          setIsEditing(false);
                        }}
                        className={`p-2.5 rounded-lg transition-colors ${!isEditing ? 'bg-blue-600 text-white' : 'bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover border border-producer-border'}`}
                        title="Reading View"
                      >
                        <Eye size={20} />
                      </button>
                      
                      {/* Edit/Save toggle - Same button position */}
                      {isEditing ? (
                        <button 
                          onClick={async () => {
                            try {
                              const res = await fetch(composerContentRoute(script.id), {
                                method: 'PATCH',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ content: editedContent }),
                              });
                              if (!res.ok) {
                                const errorBody = await res.json().catch(() => null);
                                throw new Error(errorBody?.detail || errorBody?.error || 'Failed to save');
                              }
                              
                              mutate(COMPOSER_API_KEYS.contentList);
                              setIsEditing(false);
                              toast.success('Script saved!');
                            } catch (error) {
                              console.error('Save error:', error);
                              toast.error('Failed to save');
                            }
                          }}
                          className="p-2.5 rounded-lg bg-green-600 text-white hover:bg-green-700 transition-colors"
                          title="Save Changes"
                        >
                          <Save size={20} />
                        </button>
                      ) : (
                        <button 
                          onClick={() => {
                            setEditedContent(fullContent);
                            setIsEditing(true);
                          }}
                          className="p-2.5 rounded-lg bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover border border-producer-border transition-colors"
                          title="Edit Mode"
                        >
                          <SquarePen size={20} />
                        </button>
                      )}
                      
                      <button 
                        onClick={() => {
                          toast('Feature coming soon! This will format and organize your content with AI.', {
                            icon: <Sparkles size={18} className="text-purple-400" />,
                            duration: 3000,
                          });
                        }}
                        className="p-2.5 rounded-lg bg-producer-bg-tertiary text-purple-400 hover:bg-purple-500/20 border border-purple-500/30 transition-colors"
                        title="Format with AI"
                      >
                        <Sparkles size={20} />
                      </button>
                      <button 
                        onClick={() => {
                          // Strip markdown for clean teleprompter reading
                          const stripMarkdown = (text: string): string => {
                            return text
                              // Remove headers (## Title, # Title, ### Title)
                              .replace(/^#{1,6}\s+.*$/gm, '')
                              // Remove bold/italic markers (**text**, *text*, __text__, _text_)
                              .replace(/\*\*([^*]+)\*\*/g, '$1')
                              .replace(/\*([^*]+)\*/g, '$1')
                              .replace(/__([^_]+)__/g, '$1')
                              .replace(/_([^_]+)_/g, '$1')
                              // Remove timestamp markers like **(0:00)** or (0:00)
                              .replace(/\*?\*?\(?\d+:\d+\)?\*?\*?/g, '')
                              // Remove section labels like "Opening:", "Conclusion:", etc.
                              .replace(/^(Opening|Hook|Main Content|Conclusion|Closing|Introduction|Body|Summary):\s*/gim, '')
                              // Remove inline code `code`
                              .replace(/`([^`]+)`/g, '$1')
                              // Remove links [text](url) -> text
                              .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
                              // Remove images ![alt](url)
                              .replace(/!\[([^\]]*)\]\([^)]+\)/g, '')
                              // Remove horizontal rules (---, ***, ___)
                              .replace(/^[-*_]{3,}$/gm, '')
                              // Remove blockquotes >
                              .replace(/^>\s?/gm, '')
                              // Remove bullet points (-, *, +)
                              .replace(/^[\s]*[-*+]\s+/gm, '')
                              // Remove numbered lists (1., 2., etc.)
                              .replace(/^[\s]*\d+\.\s+/gm, '')
                              // Collapse multiple newlines into double newlines (paragraph breaks)
                              .replace(/\n{3,}/g, '\n\n')
                              // Trim whitespace
                              .trim();
                          };
                          
                          const cleanScript = stripMarkdown(fullContent);
                          
                          // Encode script as base64 and pass via URL hash
                          const encodedScript = btoa(encodeURIComponent(cleanScript));
                          const teleprompterUrl = composerTeleprompterScriptUrl(encodedScript);
                          
                          // Open teleprompter in new browser tab
                          window.open(teleprompterUrl, '_blank');
                          
                          toast.success('Opening Teleprompter...', {
                            icon: <ScrollText size={18} className="text-green-400" />,
                            duration: 2000,
                          });
                        }}
                        className="p-2.5 rounded-lg bg-producer-bg-tertiary text-green-400 hover:bg-green-500/20 border border-green-500/30 transition-colors"
                        title="Open in Teleprompter"
                      >
                        <ScrollText size={20} />
                      </button>
                      
                      {/* Add to KB Dropdown - Single select, disabled if already in KB */}
                      <div className="relative">
                        <button 
                          onClick={() => {
                            if (script.in_kb) {
                              const kbName = knowledgeBases.find((kb: any) => kb.id === script.kb_id)?.display_name || 'a knowledge base';
                              toast(`Already in ${kbName}`, { icon: <BookText size={16} /> });
                              return;
                            }
                            setAddToKbDropdownOpen(!addToKbDropdownOpen);
                          }}
                          className={`p-2.5 rounded-lg transition-colors ${
                            script.in_kb 
                              ? 'bg-producer-bg-tertiary text-producer-text-muted border border-producer-border cursor-default opacity-50' 
                              : 'bg-producer-bg-tertiary text-blue-400 hover:bg-blue-500/20 border border-blue-500/30'
                          }`}
                          title={script.in_kb ? 'Already in Knowledge Base' : 'Add to Knowledge Base'}
                        >
                          <ListPlus size={20} />
                        </button>
                        
                        {/* KB Dropdown - Single Select */}
                        {addToKbDropdownOpen && !script.in_kb && (
                          <>
                            <div 
                              className="fixed inset-0 z-[100]" 
                              onClick={() => setAddToKbDropdownOpen(false)}
                            />
                            <div className="absolute right-0 top-full mt-2 w-64 bg-[#1a1d29] border border-white/10 rounded-lg shadow-xl z-[101] py-2">
                              <div className="px-3 py-2 text-11 uppercase tracking-wider font-bold text-producer-text-muted border-b border-white/10">
                                Select Knowledge Base
                              </div>
                              <div className="max-h-48 overflow-y-auto py-1">
                                {knowledgeBases.length === 0 ? (
                                  <div className="px-3 py-2 text-13 text-producer-text-muted">
                                    No knowledge bases available
                                  </div>
                                ) : (
                                  knowledgeBases.map((kb: any) => (
                                    <button 
                                      key={kb.id}
                                      onClick={async () => {
                                        setAddToKbDropdownOpen(false);
                                        const toastId = toast.loading(`Adding to ${kb.display_name || kb.name}...`);
                                        
                                        try {
                                          const res = await fetch(composerContentAddToKbRoute(script.id), {
                                            method: 'POST',
                                            headers: { 'Content-Type': 'application/json' },
                                            body: JSON.stringify({ kb_id: kb.id }),
                                          });
                                          
                                          if (!res.ok) {
                                            const error = await res.json();
                                            throw new Error(error.detail || 'Failed to add');
                                          }
                                          
                                          // Refresh content list and KB generated content
                                          mutate(COMPOSER_API_KEYS.contentList);
                                          mutate(composerKbGeneratedContentKey(kb.id));
                                          toast.success(`Added to ${kb.display_name || kb.name}!`, { id: toastId });
                                        } catch (error: any) {
                                          console.error('Add to KB error:', error);
                                          toast.error(error.message || 'Failed to add to KB', { id: toastId });
                                        }
                                      }}
                                      className="w-full flex items-center gap-3 px-3 py-2 hover:bg-white/5 text-left"
                                    >
                                      <Database size={16} className="text-blue-400 flex-shrink-0" />
                                      <span className="text-13 text-white flex-1 truncate">{kb.display_name || kb.name}</span>
                                      <span className="text-11 text-white/50">{kb.total_videos || 0}</span>
                                    </button>
                                  ))
                                )}
                              </div>
                            </div>
                          </>
                        )}
                      </div>
                      
                      {/* Delete */}
                      <button 
                        onClick={async () => {
                          if (!confirm(`Delete "${script.title}"?\n\nThis will permanently remove this content${script.in_kb ? ' and remove it from the knowledge base' : ''}.`)) return;
                          
                          const toastId = toast.loading('Deleting...');
                          try {
                            const res = await fetch(composerContentRoute(script.id), {
                              method: 'DELETE',
                            });
                            if (!res.ok) {
                              const errorBody = await res.json().catch(() => null);
                              throw new Error(errorBody?.detail || errorBody?.error || 'Delete failed');
                            }
                            
                            mutate(COMPOSER_API_KEYS.contentList);
                            setCurrentView('generated-scripts');
                            toast.success('Content deleted', { id: toastId });
                          } catch (error) {
                            console.error('Delete error:', error);
                            toast.error('Failed to delete', { id: toastId });
                          }
                        }}
                        className="p-2.5 rounded-lg bg-producer-bg-tertiary text-red-400 hover:bg-red-500/20 border border-red-500/30 transition-colors"
                        title="Delete"
                      >
                        <CircleX size={20} />
                      </button>
                    </div>
                  </div>
                  
                  {/* Content display/editor - Elegant typography for reading */}
                  <div className="py-10 px-8 md:px-16 lg:px-24 xl:px-32">
                    {!isEditing ? (
                      <article className="max-w-4xl mx-auto">
                        <div 
                          className={`text-[17px] leading-[2] text-producer-text-primary font-normal tracking-[0.015em] ${styles.scriptReadingTypography}`}
                        >
                          {formatTextIntoParagraphs(fullContent).map((paragraph: string, idx: number) => (
                            <p key={idx} className="mb-7 last:mb-0">
                              {paragraph}
                            </p>
                          ))}
                        </div>
                      </article>
                    ) : (
                      <textarea
                        value={editedContent}
                        onChange={(e) => setEditedContent(e.target.value)}
                        className="w-full min-h-[500px] text-16 leading-relaxed text-producer-text-primary bg-producer-bg-primary p-6 rounded-lg border border-producer-border font-mono focus:outline-none focus:border-blue-500 resize-y"
                      />
                    )}
                  </div>
                </div>

                {/* Frameworks Section */}
                {script.frameworks_used.length > 0 && (
                  <div className="rounded-xl p-5 border border-producer-border bg-producer-card">
                    <div className="text-13 uppercase tracking-wider font-bold text-producer-text-secondary mb-3">
                      Frameworks Used
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {script.frameworks_used.map((fw, idx) => (
                        <span 
                          key={idx} 
                          className="px-3 py-1.5 rounded-lg bg-blue-500/10 text-blue-400 text-13 font-semibold border border-blue-500/20"
                        >
                          {fw}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })()}

          {/* Transcript Editor View */}
          {currentView === 'transcript-editor' && selectedVideoId && (() => {
            const video = videos.find(v => v.video_id === selectedVideoId);
            if (!video) return null;
            
            return (
              <TranscriptEditor 
                video={video} 
                onBack={() => setCurrentView('content-library')}
                knowledgeBases={knowledgeBases}
                onDelete={() => {
                  (async () => {
                    try {
                      const res = await fetch(composerVideoRoute(video.video_id), {
                        method: 'DELETE',
                      });
                      if (!res.ok) throw new Error('Delete failed');

                      // Refresh content-library lists
                      await mutate(
                        selectedKbId
                            ? composerKbVideosKey(selectedKbId)
                            : COMPOSER_API_KEYS.allVideosList
                      );
                          await mutate(selectedKbId ? COMPOSER_API_KEYS.allVideosList : null);
                      await mutate(COMPOSER_API_KEYS.knowledgeBasesList);

                      setSelectedVideoId(null);
                      setCurrentView('content-library');
                      toast.success('Content deleted successfully');
                    } catch (error) {
                      console.error('Delete error:', error);
                      toast.error('Failed to delete content');
                    }
                  })();
                }}
              />
            );
          })()}

          {/* KB Upload View - embedded version of the modal */}
          {currentView === 'kb-upload' && (
            <KBBuildModal
              isOpen={true}
              onClose={() => setCurrentView(previousView || 'studio')}
              knowledgeBases={knowledgeBases}
              selectedKbId={dropdownKbId}
              onSelectedKbIdChange={setDropdownKbId}
              onJobCreated={() => {
                toast.success('Processing started!');
                // Refresh KB list
                mutate(COMPOSER_API_KEYS.knowledgeBasesList);
              }}
              defaultTab="audio"
              embedded={true}
            />
          )}

          {/* Profile View - placeholder for future multi-user integration */}
          {currentView === 'profile' && (
            <ComposerProfileView
              name="Admin"
              email="admin@creatorsstudioai.com"
              onClose={() => setCurrentView(previousView)}
            />
          )}
      </StudioChrome>

      {/* Modals */}
      <KBBuildModal 
        isOpen={kbModalOpen} 
        onClose={() => setKbModalOpen(false)} 
        knowledgeBases={knowledgeBases}
        selectedKbId={dropdownKbId}
        onSelectedKbIdChange={setDropdownKbId}
        defaultTab={kbModalDefaultTab}
        onJobCreated={(jobId) => {
          console.log('Job created:', jobId);
          
          // Refresh KB list from PostgreSQL (in case new KB was created)
          mutate(COMPOSER_API_KEYS.knowledgeBasesList);
          
          // Poll job status for smart enumeration feedback
          let pollCount = 0;
          const maxPolls = 60; // Poll for up to 5 minutes (60 × 5s)
          
          const pollInterval = setInterval(async () => {
            pollCount++;
            
            try {
              const response = await fetch(composerJobRoute(jobId));
              if (!response.ok) {
                clearInterval(pollInterval);
                return;
              }
              
              const job = await response.json();
              
              // Show progress for running jobs
              if (job.status === 'running' && job.enumerated > 0) {
                console.log(`Job progress: ${job.downloaded}/${job.requested} downloaded, ${job.duplicates_skipped} duplicates skipped`);
              }
              
              // Job completed successfully
              if (job.status === 'success') {
                clearInterval(pollInterval);
                
                if (job.downloaded > 0) {
                  // Show success with stats
                  const message = job.message || `Downloaded ${job.downloaded} new videos`;
                  toast.success(message, {
                    duration: 5000,
                  });
                } else if (job.duplicates_skipped > 0) {
                  // No new videos available
                  toast(`No new videos available (${job.duplicates_skipped} already downloaded)`, {
                    duration: 5000,
                  });
                }
                
                // Refresh videos list
                mutate(composerKbVideosRefreshKey(String(selectedKbId)));
              }
              
              // Job failed
              if (job.status === 'error') {
                clearInterval(pollInterval);
                toast.error(`Job failed: ${job.error_message || 'Unknown error'}`, {
                  duration: 7000,
                });
              }
              
              // Stop polling after max attempts
              if (pollCount >= maxPolls) {
                clearInterval(pollInterval);
                console.warn('⏱️ Job polling timed out after 5 minutes');
              }
              
            } catch (error) {
              console.error('Error polling job status:', error);
            }
          }, 5000); // Poll every 5 seconds
        }}
      />
      
      {/* Shared Settings Overlay - Full page, renders on top of any view */}
      {/* Note: Explore Ideas (chat mode) uses fixed Claude Haiku - no settings needed */}
      {settingsOverlayOpen && studioMode !== 'chat' && (() => {
        // Determine the active profile based on which view/mode opened settings
        // Note: Chat mode never reaches here due to guard above
        const isRewriteProfile = currentView === 'studio' && studioMode === 'rewrite';
        // Use the correct settings object directly (not the computed 'settings' which uses sourceMode)
        const overlaySettings = isRewriteProfile ? rewriterSettings : kbGenerationSettings;
        
        // Helper to update the correct settings profile
        const updateOverlaySettings = (updates: Partial<typeof overlaySettings>) => {
          if (isRewriteProfile) {
            const newSettings = { ...rewriterSettings, ...updates };
            setRewriterSettings(newSettings);
            if (typeof window !== 'undefined') {
              localStorage.setItem('composer_rewriter_settings', JSON.stringify(newSettings));
            }
          } else {
            const newSettings = { ...kbGenerationSettings, ...updates };
            setKbGenerationSettings(newSettings);
            if (typeof window !== 'undefined') {
              localStorage.setItem('composer_kb_generation_settings', JSON.stringify(newSettings));
            }
          }
        };
        
        return (
        <div className="fixed inset-0 z-50 bg-producer-bg-primary overflow-y-auto">
          <div className="max-w-4xl mx-auto p-6">
            {/* Header with Close button */}
            <div className="flex items-center justify-between mb-6 pb-4 border-b border-producer-border">
              <div>
                <h3 className="text-18 font-bold text-producer-text-primary">Generation Settings</h3>
                {/* Profile Indicator + AI Prompt Helper Toggle */}
                <div className="mt-2 flex items-center gap-3">
                  {/* Profile Indicator - chip style matching Studio */}
                  <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-12 font-medium border ${
                    isRewriteProfile
                      ? 'text-teal-400 border-teal-500/50' 
                      : 'text-blue-400 border-blue-500/50'
                  }`}>
                    <span className="w-1.5 h-1.5 rounded-full bg-current"></span>
                    {isRewriteProfile 
                      ? 'Clarify Writing Profile' 
                      : 'Compose Content Profile'}
                  </div>
                  
                  {/* AI Prompt Helper Toggle - Only show for Compose Content mode */}
                  {!isRewriteProfile && (
                    <button
                      onClick={() => {
                        const newValue = !kbGenerationSettings.usePromptHelper;
                        setKbGenerationSettings(prev => ({ ...prev, usePromptHelper: newValue }));
                        // Persist to localStorage
                        if (typeof window !== 'undefined') {
                          const stored = localStorage.getItem('composer_kb_generation_settings');
                          const parsed = stored ? JSON.parse(stored) : {};
                          localStorage.setItem('composer_kb_generation_settings', JSON.stringify({ ...parsed, usePromptHelper: newValue }));
                        }
                      }}
                      className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-12 font-medium border transition-colors ${
                        kbGenerationSettings.usePromptHelper
                          ? 'text-purple-400 border-purple-500/50 bg-purple-500/10' 
                          : 'text-producer-text-muted border-producer-border hover:border-purple-500/30'
                      }`}
                      title={kbGenerationSettings.usePromptHelper 
                        ? "AI will automatically refine your prompts for better results" 
                        : "Click to enable AI prompt refinement"}
                    >
                      <Wand2 size={12} />
                      AI Prompt Helper
                      {kbGenerationSettings.usePromptHelper && <Check size={12} />}
                    </button>
                  )}
                  
                  {/* TTS Ready Toggle - Uses contractions, strips markdown for spoken delivery */}
                  <button
                    onClick={() => {
                      const newValue = isRewriteProfile 
                        ? !rewriterSettings.ttsReady 
                        : !kbGenerationSettings.ttsReady;
                      if (isRewriteProfile) {
                        setRewriterSettings(prev => ({ ...prev, ttsReady: newValue }));
                        if (typeof window !== 'undefined') {
                          const stored = localStorage.getItem('composer_rewriter_settings');
                          const parsed = stored ? JSON.parse(stored) : {};
                          localStorage.setItem('composer_rewriter_settings', JSON.stringify({ ...parsed, ttsReady: newValue }));
                        }
                      } else {
                        setKbGenerationSettings(prev => ({ ...prev, ttsReady: newValue }));
                        if (typeof window !== 'undefined') {
                          const stored = localStorage.getItem('composer_kb_generation_settings');
                          const parsed = stored ? JSON.parse(stored) : {};
                          localStorage.setItem('composer_kb_generation_settings', JSON.stringify({ ...parsed, ttsReady: newValue }));
                        }
                      }
                    }}
                    className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-12 font-medium border transition-colors ${
                      (isRewriteProfile ? rewriterSettings.ttsReady : kbGenerationSettings.ttsReady)
                        ? 'text-teal-400 border-teal-500/50 bg-teal-500/10' 
                        : 'text-producer-text-muted border-producer-border hover:border-teal-500/30'
                    }`}
                    title={(isRewriteProfile ? rewriterSettings.ttsReady : kbGenerationSettings.ttsReady)
                      ? "Output will use contractions (don't, can't) and no markdown - ready for TTS or speaking" 
                      : "Click to enable TTS-ready output with natural contractions"}
                  >
                    <Mic size={12} />
                    TTS Ready
                    {(isRewriteProfile ? rewriterSettings.ttsReady : kbGenerationSettings.ttsReady) && <Check size={12} />}
                  </button>
                </div>
              </div>
              <button
                onClick={() => setSettingsOverlayOpen(false)}
                className="p-2 rounded-lg text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover transition-colors"
                title="Close"
              >
                <X size={20} />
              </button>
            </div>
              
            <div className="space-y-6">
              {/* LLM Model & Output Format - Side by side */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* LLM Model Selection */}
                <div>
                  <label className="block text-13 font-semibold text-producer-text-primary mb-2">
                    LLM Model Selection
                  </label>
                  {/* Check if we're in rewrite/clarify mode */}
                  {isRewriteProfile ? (
                    writingAssistModelsData?.models ? (
                      <select
                        value={overlaySettings.llmModel || writingAssistModelsData?.default_model_id || ''}
                        onChange={(e) => updateOverlaySettings({ llmModel: e.target.value })}
                        className="w-full px-3 py-2 rounded-lg border border-producer-border bg-producer-bg-secondary text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
                      >
                        {writingAssistModelsData.models.map((modelObj: any) => {
                          const pricing = `$${modelObj.cost_per_1k_input}/$${modelObj.cost_per_1k_output}`;
                          return (
                            <option key={modelObj.id} value={modelObj.id}>
                              {modelObj.display_name || modelObj.id} - {pricing} per 1K tokens
                            </option>
                          );
                        })}
                      </select>
                    ) : (
                      <div className="text-13 text-producer-text-muted p-4">Loading models...</div>
                    )
                  ) : (
                    /* Generate/Compose mode uses Content Generation models */
                    llmModelsLoading ? (
                      <div className="text-13 text-producer-text-muted p-4">Loading models...</div>
                    ) : llmModelsData?.models ? (
                      <select
                        value={overlaySettings.llmModel || llmModelsData?.default_model_id || ''}
                        onChange={(e) => updateOverlaySettings({ llmModel: e.target.value })}
                        className="w-full px-3 py-2 rounded-lg border border-producer-border bg-producer-bg-secondary text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
                      >
                        {llmModelsData.models.map((modelObj: any) => {
                          const pricing = `$${modelObj.cost_per_1k_input}/$${modelObj.cost_per_1k_output}`;
                          return (
                            <option key={modelObj.id} value={modelObj.id}>
                              {modelObj.display_name || modelObj.id} - {pricing} per 1K tokens
                            </option>
                          );
                        })}
                      </select>
                    ) : (
                      <div className="text-13 text-red-500 p-4">Failed to load models. Using defaults.</div>
                    )
                  )}
                </div>
                
                {/* Output Format */}
                <div>
                  <label className="block text-13 font-semibold text-producer-text-primary mb-2">
                    Output Format
                  </label>
                  <select
                    value={overlaySettings.outputFormat}
                    onChange={(e) => updateOverlaySettings({ outputFormat: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-producer-border bg-producer-bg-secondary text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
                  >
                    {isRewriteProfile ? (
                      <>
                        <option value="Organize my thoughts">Organize my thoughts</option>
                        <option value="Format with headings">Format with headings</option>
                        <option value="Rewrite completely">Rewrite completely</option>
                      </>
                    ) : (
                      <>
                        <option value="Single Script">Single Script</option>
                        <option value="3-Part Series">3-Part Series</option>
                        <option value="5-Part Course">5-Part Course</option>
                        <option value="Article">Article</option>
                        <option value="Meeting Notes">Meeting Notes</option>
                        <option value="Academic Paper">Academic Paper</option>
                        <option value="Transcript (cleaned)">Transcript (cleaned)</option>
                      </>
                    )}
                  </select>
                </div>
              </div>
              
              {/* Speaking Style - Multi-select chips */}
              <ComposerOverlaySpeakingStyleChips
                isRewriteProfile={isRewriteProfile}
                options={['Professional', 'Conversational', 'Storytelling', 'Clear & Simple Language', 'Educational', 'College Level', 'Persuasive']}
                selected={overlaySettings.speakingStyle || []}
                onToggle={(style) => {
                  const current = overlaySettings.speakingStyle || [];
                  const isSelected = current.includes(style);
                  if (isSelected) {
                    updateOverlaySettings({ speakingStyle: current.filter((s) => s !== style) });
                  } else {
                    updateOverlaySettings({ speakingStyle: [...current, style] });
                  }
                }}
              />
              
              {/* Content Frameworks - Only for KB Generation / Compose mode */}
              {!isRewriteProfile && (
                <ComposerOverlayContentFrameworksChips
                  options={['Storytelling', "Hero's Journey", 'Problem-Solution', 'Before-After', 'Comparison', 'Educational', 'Open Loop', 'Hook-Driven', 'Question-Answer', 'Case Study']}
                  selected={overlaySettings.contentFrameworks || []}
                  onToggle={(framework) => {
                    const current = overlaySettings.contentFrameworks || [];
                    const isSelected = current.includes(framework);
                    if (isSelected) {
                      updateOverlaySettings({ contentFrameworks: current.filter((f) => f !== framework) });
                    } else {
                      updateOverlaySettings({ contentFrameworks: [...current, framework] });
                    }
                  }}
                />
              )}
              
              {/* Content Length - Different display for rewrite vs generate */}
              {isRewriteProfile ? (
                /* Rewrite mode: Shorter/Same/Longer chips */
                <ComposerOverlayOutputLengthChips
                  value={(rewriterSettings.lengthPreference || 'Same') as 'Shorter' | 'Same' | 'Longer'}
                  onChange={(value) => updateOverlaySettings({ lengthPreference: value })}
                />
              ) : (
                /* Generate mode: Slider for duration */
                <ComposerOverlayContentLengthSlider
                  valueMinutes={overlaySettings.scriptDuration}
                  minMinutes={1}
                  maxMinutes={15}
                  resetMinutes={7}
                  stepMinutes={3}
                  onChangeMinutes={(minutes) => updateOverlaySettings({ scriptDuration: minutes })}
                />
              )}
              
              {/* Structure & Enhancements - Both modes, chip style */}
              <ComposerOverlayStructureEnhancementsChips
                options={['Paragraph structure', 'Format with headings', 'Fix grammar', 'Organize my thoughts']}
                selectedEnhancements={overlaySettings.structureEnhancements || []}
                isRewriteProfile={isRewriteProfile}
                onToggleEnhancement={(enhancement) => {
                  const currentEnhancements = overlaySettings.structureEnhancements || [];
                  const isSelected = currentEnhancements.includes(enhancement);
                  const updated = isSelected
                    ? currentEnhancements.filter((s: string) => s !== enhancement)
                    : [...currentEnhancements, enhancement];
                  updateOverlaySettings({ structureEnhancements: updated });
                }}
              />
              
              {/* Blacklist Terms - Read Only */}
              <ComposerOverlayBlacklistTermsReadOnly terms={systemBlacklist} />
            </div>
              
            {/* Auto-save indicator */}
            <ComposerOverlayAutosaveFooter />
          </div>
        </div>
      );
      })()}
      
      {/* KB Selector Modal */}
      <ComposerKbSelectorModal
        isOpen={kbSelectorOpen}
        knowledgeBases={knowledgeBases}
        selectedKbId={dropdownKbId}
        studioMode={studioMode}
        onClose={() => setKbSelectorOpen(false)}
        onSelectKbId={(kbId) => {
          setDropdownKbId(kbId);
          setKbSelectorOpen(false);
          studioTextareaRef.current?.focus();
        }}
      />
      
      {/* Toast notifications */}

    </>
  );
}
