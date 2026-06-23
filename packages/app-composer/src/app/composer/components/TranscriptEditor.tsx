'use client';

import { fetcher } from '@/lib/api';
import toast from "@/lib/toast";
import { CircleX, Database, Download, ExternalLink, Eye, ListPlus, Save, ScrollText, Sparkles, SquarePen } from 'lucide-react';
import { useEffect, useState } from 'react';
import useSWR, { mutate } from 'swr';
import { composerTeleprompterScriptUrl, composerVideoTranscriptJsonKey, composerVideoTranscriptRoute } from '../composer-boundary';

interface Video {
  id: string;
  video_id: string;
  title: string;
  channel: string;
  duration: string;
  thumbnail: string;
  source_format?: string;
  content_type?: string;
}

interface TranscriptEditorProps {
  video: Video;
  onBack: () => void;
  knowledgeBases?: any[];
  onDelete?: () => void;
}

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

// Helper: Render thumbnail placeholder (matching grid view badge style)
const renderThumbnailPlaceholder = (video: Video) => {
  const contentType = video.content_type || 'video';
  
  // Only YouTube videos get clickable thumbnails
  if (contentType === 'youtube') {
    return (
      <a 
        href={`https://www.youtube.com/watch?v=${video.video_id}`}
        target="_blank"
        rel="noopener noreferrer"
        className="relative w-40 aspect-video rounded-lg overflow-hidden bg-producer-bg-tertiary flex-shrink-0 block hover:opacity-80 transition-opacity shadow-lg"
      >
        <img
          src={video.thumbnail}
          alt={video.title}
          className="w-full h-full object-cover"
        />
      </a>
    );
  }
  
  // Non-YouTube: Show gradient badge with file type (matching grid view)
  const title = video.title || '';
  const extension = title.split('.').pop()?.toUpperCase() || 'FILE';
  const displayExt = extension.slice(0, 4); // Max 4 chars
  
  // VIBRANT gradient backgrounds matching grid view
  const backgrounds: Record<string, string> = {
    'documents': 'bg-gradient-to-br from-blue-700 via-blue-600 to-indigo-700',
    'audio': 'bg-gradient-to-br from-pink-700 via-rose-600 to-red-700',
    'video': 'bg-gradient-to-br from-teal-700 via-cyan-600 to-emerald-700'
  };
  const background = backgrounds[contentType] || backgrounds['video'];
  
  return (
    <div 
      className={`relative w-40 aspect-video rounded-lg overflow-hidden flex-shrink-0 flex flex-col items-center justify-center ${background} shadow-lg`}
    >
      <div className="text-[42px] font-black text-white tracking-widest drop-shadow-2xl">
        {displayExt}
      </div>
    </div>
  );
};

export default function TranscriptEditor({ video, onBack, knowledgeBases = [], onDelete }: TranscriptEditorProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [editedTranscript, setEditedTranscript] = useState('');
  const [addToKbDropdownOpen, setAddToKbDropdownOpen] = useState(false);

  const isUploadedDocument = video.source_format === 'upload_document' || video.content_type === 'documents';
  const isUploadedMedia = video.source_format === 'upload_audio';

  const fileExtension = (video.title?.split('.').pop() || '').trim().toLowerCase();
  const isPdfLikeDocument = isUploadedDocument && (fileExtension === 'pdf' || fileExtension === 'docx');
  const isTextBasedContent = !isPdfLikeDocument;

  const ragflowUiBase = (process.env.NEXT_PUBLIC_RAGFLOW_UI_URL || 'http://localhost:8080').replace(/\/$/, '');

  const openOriginalFile = () => {
    window.open(composerVideoTranscriptRoute(video.video_id), '_blank', 'noopener,noreferrer');
  };

  const openTeleprompter = (text: string) => {
    // Matches Generated Content DetailView behavior (strip markdown, base64 encode, open teleprompter)
    const stripMarkdown = (value: string): string => {
      return value
        .replace(/^#{1,6}\s+.*$/gm, '')
        .replace(/\*\*([^*]+)\*\*/g, '$1')
        .replace(/\*([^*]+)\*/g, '$1')
        .replace(/__([^_]+)__/g, '$1')
        .replace(/_([^_]+)_/g, '$1')
        .replace(/\*?\*?\(?\d+:\d+\)?\*?\*?/g, '')
        .replace(/^(Opening|Hook|Main Content|Conclusion|Closing|Introduction|Body|Summary):\s*/gim, '')
        .replace(/`([^`]+)`/g, '$1')
        .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
        .replace(/!\[([^\]]*)\]\([^)]+\)/g, '')
        .replace(/^[-*_]{3,}$/gm, '')
        .replace(/^>\s?/gm, '')
        .replace(/^[\s]*[-*+]\s+/gm, '')
        .replace(/^[\s]*\d+\.\s+/gm, '')
        .replace(/\n{3,}/g, '\n\n')
        .trim();
    };

    const cleanText = stripMarkdown(text);
    const encodedScript = btoa(encodeURIComponent(cleanText));
    const teleprompterUrl = composerTeleprompterScriptUrl(encodedScript);
    window.open(teleprompterUrl, '_blank');

    toast.success('Opening Teleprompter...', {
      icon: <ScrollText size={18} className="text-green-400" />,
      duration: 2000,
    });
  };

  // Fetch transcript from PostgreSQL (JSON format with enriched text)
  const { data: transcriptData, error: transcriptError, isLoading: transcriptLoading } = useSWR(
    composerVideoTranscriptJsonKey(video.video_id),
    fetcher
  );

  // Update edited transcript when data loads
  useEffect(() => {
    if (transcriptData?.enhanced_transcript) {
      setEditedTranscript(transcriptData.enhanced_transcript);
    }
  }, [transcriptData]);

  const handleSaveTranscript = async () => {
    if (!editedTranscript.trim()) {
      toast.error('Transcript cannot be empty');
      return;
    }

    try {
      const res = await fetch(composerVideoTranscriptRoute(video.video_id), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enhanced_transcript: editedTranscript }),
      });

      if (!res.ok) throw new Error('Failed to save transcript');

      toast.success('Transcript saved successfully!');
      mutate(composerVideoTranscriptJsonKey(video.video_id)); // Refresh transcript data
      setIsEditing(false);
    } catch (error) {
      console.error('Save transcript error:', error);
      toast.error('Failed to save transcript');
    }
  };

  const handleDownloadTranscript = () => {
    const text = transcriptData?.enhanced_transcript || '';
    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${video.title.replace(/[^a-z0-9]/gi, '_')}_transcript.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      {/* Video header */}
      <div className="rounded-lg p-4 border border-producer-border bg-producer-card">
        <div className="flex items-start gap-4">
          {renderThumbnailPlaceholder(video)}
          <div className="flex-1 min-w-0">
            <h3 className="text-16 font-bold text-producer-text-primary mb-1" title={video.title}>
              {video.title}
            </h3>
            <p className="text-13 text-producer-text-muted mb-2">
              {video.channel} • {video.duration}
            </p>
            <button
              onClick={onBack}
              className="text-12 text-blue-400 hover:text-blue-300 font-semibold"
            >
              ← Back to Content Library
            </button>
          </div>
        </div>
      </div>

      {/* Transcript content */}
      <div className="rounded-xl border border-producer-border bg-producer-card">
        <div className="flex items-center justify-between p-5 border-b border-producer-border">
          <h4 className="text-13 uppercase tracking-wider font-bold text-producer-text-secondary">
            {isUploadedDocument ? 'Document' : 'Transcript'}
          </h4>
          
          {/* Icon Toolbar */}
          <div className="flex items-center gap-3">
            {/* View/Edit Mode Icons */}
            <button 
              onClick={() => setIsEditing(false)}
              className={`p-2.5 rounded-lg transition-colors ${!isEditing ? 'bg-blue-600 text-white' : 'bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover border border-producer-border'}`}
              title="Reading View"
            >
              <Eye size={20} />
            </button>
            
            {/* Edit/Save toggle - Same button position */}
            {isEditing ? (
              <button 
                onClick={handleSaveTranscript}
                className="p-2.5 rounded-lg bg-green-600 text-white hover:bg-green-700 transition-colors"
                title="Save Changes"
              >
                <Save size={20} />
              </button>
            ) : (
              <button 
                onClick={() => setIsEditing(true)}
                className="p-2.5 rounded-lg bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover border border-producer-border transition-colors"
                title="Edit Mode"
              >
                <SquarePen size={20} />
              </button>
            )}
            
            {isTextBasedContent && (
              <>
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
                    const text = transcriptData?.enhanced_transcript || '';
                    if (!text.trim()) {
                      toast.error('No text available for teleprompter');
                      return;
                    }
                    openTeleprompter(text);
                  }}
                  className="p-2.5 rounded-lg bg-producer-bg-tertiary text-green-400 hover:bg-green-500/20 border border-green-500/30 transition-colors"
                  title="Open in Teleprompter"
                >
                  <ScrollText size={20} />
                </button>
              </>
            )}

            {isPdfLikeDocument && (
              <button
                onClick={openOriginalFile}
                className="p-2.5 rounded-lg bg-producer-bg-tertiary text-producer-text-muted hover:text-producer-text-primary hover:bg-producer-hover border border-producer-border transition-colors"
                title="Open file"
              >
                <ExternalLink size={20} />
              </button>
            )}
            
            {/* Add to KB Dropdown - Single select */}
            <div className="relative">
              <button 
                onClick={() => setAddToKbDropdownOpen(!addToKbDropdownOpen)}
                className="p-2.5 rounded-lg bg-producer-bg-tertiary text-blue-400 hover:bg-blue-500/20 border border-blue-500/30 transition-colors"
                title="Add to Knowledge Base"
              >
                <ListPlus size={20} />
              </button>
              
              {/* KB Dropdown - Single Select */}
              {addToKbDropdownOpen && (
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
                              toast(`Adding to ${kb.display_name || kb.name} - Feature coming soon!`, {
                                icon: <ListPlus size={18} className="text-blue-400" />,
                              });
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
              onClick={() => {
                if (!confirm(`Delete "${video.title}"?\n\nThis will remove this content from the library.`)) return;
                if (onDelete) {
                  onDelete();
                } else {
                  toast('Delete functionality coming soon!', { icon: <CircleX size={18} className="text-red-400" /> });
                }
              }}
              className="p-2.5 rounded-lg bg-producer-bg-tertiary text-red-400 hover:bg-red-500/20 border border-red-500/30 transition-colors"
              title="Delete"
            >
              <CircleX size={20} />
            </button>
          </div>
        </div>

        {/* Transcript display - Elevated typography for reading */}
        <div className="py-10 px-8 md:px-16 lg:px-24 xl:px-32">
          {transcriptLoading ? (
            <div className="text-center py-12 text-15 text-producer-text-muted">
              Loading transcript...
            </div>
          ) : transcriptError ? (
            isUploadedMedia && (transcriptError as any)?.status === 404 ? (
              <div className="text-center py-12 text-15 text-producer-text-muted">
                Transcription is still processing. Check back in a few minutes.
              </div>
            ) : (
              <div className="text-center py-12 text-15 text-red-400">
                Failed to load transcript: {transcriptError.message || 'Unknown error'}
              </div>
            )
          ) : !transcriptData?.enhanced_transcript ? (
            <div className="text-center py-12 text-15 text-producer-text-muted">
              No transcript available for this video.
            </div>
          ) : isEditing ? (
            <textarea
              value={editedTranscript}
              onChange={(e) => setEditedTranscript(e.target.value)}
              className="w-full min-h-[500px] p-6 rounded-lg border border-producer-border bg-producer-bg-primary text-producer-text-primary text-16 leading-relaxed font-mono focus:outline-none focus:border-blue-500 resize-y"
              placeholder="Edit transcript here..."
            />
          ) : (
            /* Elegant Reading View - Matching mockup typography */
            <article className="max-w-4xl mx-auto">
              {isUploadedDocument && transcriptData?.source === 'document_placeholder' && (
                <div className="mb-8 rounded-lg border border-producer-border bg-producer-bg-tertiary/40 p-4 text-13 text-producer-text-secondary">
                  <div className="font-semibold text-producer-text-primary mb-1">Uploaded document</div>
                  <div>
                    This document preview isn’t available here yet. Please use Download file.
                  </div>
                </div>
              )}
              <div 
                className="text-[17px] leading-[2] text-producer-text-primary font-normal tracking-[0.015em]"
                style={{ 
                  fontFamily: 'ui-serif, Georgia, Cambria, "Times New Roman", Times, serif',
                  wordSpacing: '0.05em',
                }}
              >
                {isUploadedDocument && transcriptData?.source === 'document_placeholder' ? null : (
                  formatTextIntoParagraphs(transcriptData.enhanced_transcript).map((paragraph: string, idx: number) => (
                    <p key={idx} className="mb-7 last:mb-0">
                      {paragraph}
                    </p>
                  ))
                )}
              </div>
            </article>
          )}
        </div>

        {/* Action buttons */}
        <div className="flex items-center justify-end gap-3 p-5 border-t border-producer-border">
          {isUploadedDocument && (
            <button
              onClick={openOriginalFile}
              className="px-4 py-2 rounded-lg bg-producer-bg-tertiary border border-producer-border text-producer-text-primary text-13 font-semibold hover:bg-producer-hover transition-colors"
              title="Download original file"
            >
              <span className="inline-flex items-center gap-2">
                <Download size={16} className="text-producer-text-muted" />
                Download file
              </span>
            </button>
          )}

          {!isUploadedDocument && (
            <button 
              onClick={handleDownloadTranscript}
              disabled={!transcriptData?.enhanced_transcript}
              className="px-4 py-2 rounded-lg bg-producer-bg-tertiary border border-producer-border text-producer-text-primary text-13 font-semibold hover:bg-producer-hover transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              title="Download transcript as .txt"
            >
              Download .txt
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
