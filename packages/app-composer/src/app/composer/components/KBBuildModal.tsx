'use client';

import toast from "@/lib/toast";
import { Bookmark, FileText, Mic, X, Youtube } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { COMPOSER_API_KEYS, composerJobRoute } from '../composer-boundary';

interface KBBuildModalProps {
  isOpen: boolean;
  onClose: () => void;
  knowledgeBases: Array<{ id: string; name: string; chunk_num: number }>;
  onJobCreated?: (jobId: string) => void;
  defaultTab?: 'youtube' | 'documents' | 'audio';
  embedded?: boolean; // When true, renders as a view instead of modal
  selectedKbId?: string | null;
  onSelectedKbIdChange?: (kbId: string | null) => void;
}

type SourceType = 'youtube' | 'pdfs' | 'audio-video' | null;

type UploadJobStatus = 'queued' | 'running' | 'success' | 'error' | 'canceled' | 'unknown';

type QueuedUploadJob = {
  fileName: string;
  jobId: string;
  status: UploadJobStatus;
  message?: string | null;
};

export default function KBBuildModal({
  isOpen,
  onClose,
  knowledgeBases,
  onJobCreated,
  defaultTab,
  embedded = false,
  selectedKbId,
  onSelectedKbIdChange,
}: KBBuildModalProps) {
  const [selectedKB, setSelectedKB] = useState('');
  const [newKBName, setNewKBName] = useState('');
  const [sourceType, setSourceType] = useState<SourceType>(null); // Start with nothing selected
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [selectedFiles, setSelectedFiles] = useState<FileList | null>(null);
  const [maxItems, setMaxItems] = useState(3); // Changed from 5 to 3 (matches backend DEFAULT_MAX_ITEMS)
  const [autoAnalyze, setAutoAnalyze] = useState(true);
  const [highQualityOnly, setHighQualityOnly] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [queuedJobs, setQueuedJobs] = useState<QueuedUploadJob[]>([]);

  // Set sourceType when modal opens with defaultTab
  useEffect(() => {
    if ((isOpen || embedded) && defaultTab) {
      const mappedType = defaultTab === 'youtube' ? 'youtube' : defaultTab === 'documents' ? 'pdfs' : 'audio-video';
      setSourceType(mappedType);
    }
  }, [isOpen, defaultTab, embedded]);

  // Keep KB selection in sync with the parent (Studio selector), but avoid overriding
  // when the user is actively creating a new KB.
  useEffect(() => {
    if (!isOpen && !embedded) return;
    if (selectedKB === 'create-new') return;

    const next = selectedKbId ?? '';
    if (next !== selectedKB) {
      setSelectedKB(next);
    }
  }, [embedded, isOpen, selectedKbId, selectedKB]);

  if (!isOpen && !embedded) return null;

  const isCreatingNew = selectedKB === 'create-new';
  const canSubmit = 
    (isCreatingNew ? newKBName.trim() : selectedKB) && 
    (sourceType === 'youtube' ? youtubeUrl.trim() : selectedFiles && selectedFiles.length > 0);

  const detectYouTubeType = (url: string): 'video' | 'playlist' | 'channel' => {
    const normalizedUrl = url.trim();
    if (!normalizedUrl) return 'video';

    try {
      const parsed = new URL(normalizedUrl);
      const pathname = parsed.pathname.toLowerCase();

      if (parsed.searchParams.has('v') || pathname.startsWith('/shorts/') || parsed.hostname === 'youtu.be') {
        return 'video';
      }

      if (pathname.includes('/playlist') || parsed.searchParams.has('list')) return 'playlist';
      if (pathname.includes('/@') || pathname.includes('/c/') || pathname.includes('/channel/')) return 'channel';
    } catch {
      if (normalizedUrl.includes('watch?v=') || normalizedUrl.includes('youtu.be/')) return 'video';
      if (normalizedUrl.includes('/playlist') || normalizedUrl.includes('list=')) return 'playlist';
      if (normalizedUrl.includes('/@') || normalizedUrl.includes('/c/') || normalizedUrl.includes('/channel/')) return 'channel';
    }

    return 'video';
  };

  const formatUploadError = (errorData: any, fallback: string) => {
    const detail = errorData?.detail ?? errorData?.message ?? errorData?.error;
    if (!detail) return fallback;

    if (typeof detail === 'string') return detail;

    if (Array.isArray(detail)) {
      const parts = detail
        .map((item) => {
          if (!item) return '';
          if (typeof item === 'string') return item;
          if (typeof item?.msg === 'string') return item.msg;
          try {
            return JSON.stringify(item);
          } catch {
            return String(item);
          }
        })
        .filter(Boolean);
      return parts.length ? parts.join('; ') : fallback;
    }

    if (typeof detail === 'object') {
      try {
        return JSON.stringify(detail);
      } catch {
        return fallback;
      }
    }

    return String(detail);
  };

  const handleStartProcessing = async () => {
    if (!canSubmit) return;
    
    setUploading(true);
    setError('');
    
    try {
      let kbId = selectedKB;
      
      // Step 1: Create new KB if needed
      // Backend handles EVERYTHING: RAGFlow dataset + seed doc + chat + optimized config
      // See: packages/downloader/docs/KB-CHAT-PROVISIONING-CONFIG.md
      if (isCreatingNew) {
        const response = await fetch(COMPOSER_API_KEYS.knowledgeBasesCreate, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: newKBName.trim(),
            display_name: newKBName.trim(),
            description: `Knowledge base created from ${sourceType === 'youtube' ? 'YouTube' : sourceType === 'pdfs' ? 'documents' : 'audio/video'}`
          })
        });
        
        if (!response.ok) {
          let errorData: any = null;
          try {
            errorData = await response.json();
          } catch {
            try {
              errorData = { detail: await response.text() };
            } catch {
              errorData = null;
            }
          }
          throw new Error(formatUploadError(errorData, 'Failed to create Knowledge Base'));
        }
        
        const kbData = await response.json();
        kbId = kbData.id;

        setSelectedKB(kbId);
        onSelectedKbIdChange?.(kbId);
        
        // Show feedback about KB creation (includes RAGFlow dataset + chat)
        toast.success(`Knowledge Base "${newKBName.trim()}" created!`, { duration: 2000 });
      }
      
      // Step 2: Handle different source types
      if (sourceType === 'youtube') {
        const jobType = detectYouTubeType(youtubeUrl);
        
        const jobResponse = await fetch(COMPOSER_API_KEYS.jobsCreate, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            job_type: jobType,
            url: youtubeUrl.trim(),
            kb_id: kbId,
            max_items: jobType === 'video' ? 1 : maxItems,
            enrichment_enabled: autoAnalyze,
            high_quality_only: highQualityOnly
          })
        });
        
        if (!jobResponse.ok) {
          let errorData: any = null;
          try {
            errorData = await jobResponse.json();
          } catch {
            try {
              errorData = { detail: await jobResponse.text() };
            } catch {
              errorData = null;
            }
          }
          throw new Error(formatUploadError(errorData, 'Failed to create job'));
        }
        
        const jobData = await jobResponse.json();
        
        // Show immediate feedback
        const typeLabel = jobType === 'video' ? 'video' : jobType === 'playlist' ? 'playlist' : 'channel';
        toast.success(
          `${typeLabel.charAt(0).toUpperCase() + typeLabel.slice(1)} job started! Finding new videos...`,
          { duration: 3000 }
        );
        
        // Notify parent component
        if (onJobCreated) {
          onJobCreated(jobData.id);
        }
        
        // Close modal and reset
        onClose();
        setYoutubeUrl('');
        setNewKBName('');
        // Intentionally keep selectedKB so the user's KB selection persists.
        
      } else if (sourceType === 'audio-video' || sourceType === 'pdfs') {
        // Handle file uploads (audio/video/documents)
        if (!selectedFiles || selectedFiles.length === 0) {
          throw new Error('Please select at least one file');
        }

        const endpoint = sourceType === 'audio-video' 
          ? COMPOSER_API_KEYS.fileUploadAudio
          : COMPOSER_API_KEYS.fileUploadDocument;
        
        const maxSize = sourceType === 'audio-video' ? 500 * 1024 * 1024 : 50 * 1024 * 1024;


        // Upload each file (creates an async job per file)
        const uploadPromises = Array.from(selectedFiles).map(async (file) => {
          // Validate file size
          if (file.size > maxSize) {
            const sizeMB = maxSize / (1024 * 1024);
            throw new Error(`${file.name} is too large (max ${sizeMB}MB)`);
          }

          const formData = new FormData();
          formData.append('file', file);
          formData.append('kb_id', kbId);
          formData.append('title', file.name);

          const uploadResponse = await fetch(endpoint, {
            method: 'POST',
            body: formData
          });

          if (!uploadResponse.ok) {
            const errorData = await uploadResponse
              .json()
              .catch(() => null);
            const fallback = `Failed to upload ${file.name}`;

            // Next.js can truncate large uploads unless configured (shows up as 422 from FastAPI).
            // If that happens, provide a more actionable message.
            if (uploadResponse.status === 413) {
              throw new Error(`${file.name} is too large for the server.`);
            }

            const message = formatUploadError(errorData, fallback);
            throw new Error(message);
          }

          const result = await uploadResponse.json();
          return {
            fileName: file.name,
            jobId: result?.job_id as string,
          };
        });

        const results = await Promise.all(uploadPromises);

        // Surface async status so users know parsing/transcription is happening.
        const newJobs: QueuedUploadJob[] = results
          .filter((r) => r?.jobId)
          .map((r) => ({
            fileName: r.fileName,
            jobId: r.jobId,
            status: 'queued' as const,
            message: 'Queued. This can take a few minutes.'
          }));
        if (newJobs.length) {
          setQueuedJobs((prev) => [...newJobs, ...prev]);
        }

        const fileCount = selectedFiles.length;
        const action = sourceType === 'audio-video'
          ? 'Transcribing + indexing (usually 1–3 minutes)...'
          : 'Indexing + parsing (usually 1–5 minutes)...';
        toast.success(
          `${fileCount} file${fileCount > 1 ? 's' : ''} uploaded. ${action}`,
          { duration: 3000 }
        );

        // Keep modal open so users can see progress and/or upload more files.
        setSelectedFiles(null);
      }
      
    } catch (err: any) {
      console.error('Upload error:', err);
      const errorMessage = err.message || 'Something went wrong';
      setError(errorMessage);
      toast.error(errorMessage, {
        duration: 5000,
      });
    } finally {
      setUploading(false);
    }
  };

  const jobStatusBadge = useMemo(() => {
    const statusToUi: Record<UploadJobStatus, { label: string; classes: string }> = {
      queued: { label: 'Queued', classes: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30' },
      running: { label: 'Processing', classes: 'bg-blue-500/10 text-blue-400 border-blue-500/30' },
      success: { label: 'Done', classes: 'bg-green-500/10 text-green-400 border-green-500/30' },
      error: { label: 'Failed', classes: 'bg-red-500/10 text-red-400 border-red-500/30' },
      canceled: { label: 'Canceled', classes: 'bg-producer-bg-primary text-producer-text-secondary border-producer-border' },
      unknown: { label: 'Working', classes: 'bg-producer-bg-primary text-producer-text-secondary border-producer-border' },
    };
    return statusToUi;
  }, []);

  // Poll async job statuses so users get visible feedback.
  useEffect(() => {
    if ((!isOpen && !embedded) || queuedJobs.length === 0) return;

    let cancelled = false;
    const isTerminal = (status: UploadJobStatus) => ['success', 'error', 'canceled'].includes(status);

    const tick = async () => {
      const jobsToPoll = queuedJobs.filter((j) => !isTerminal(j.status));
      if (jobsToPoll.length === 0) return;

      const updates = await Promise.allSettled(
        jobsToPoll.map(async (job) => {
          const res = await fetch(composerJobRoute(job.jobId), { cache: 'no-store' });
          if (!res.ok) return null;
          const data = await res.json().catch(() => null);
          const status = (data?.status as UploadJobStatus) || 'unknown';
          const message = (data?.message as string) ?? null;
          return { jobId: job.jobId, status, message };
        })
      );

      if (cancelled) return;

      const byId = new Map<string, { status: UploadJobStatus; message: string | null }>();
      for (const u of updates) {
        if (u.status === 'fulfilled' && u.value?.jobId) {
          byId.set(u.value.jobId, { status: u.value.status, message: u.value.message });
        }
      }

      if (byId.size === 0) return;
      setQueuedJobs((prev) =>
        prev.map((j) => {
          const upd = byId.get(j.jobId);
          if (!upd) return j;
          return {
            ...j,
            status: upd.status,
            message: upd.message ?? j.message,
          };
        })
      );
    };

    // immediate + interval
    tick();
    const interval = setInterval(tick, 2000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [queuedJobs, isOpen, embedded]);

  const queuedJobsPanel = queuedJobs.length > 0 && (
    <div className="mt-4 rounded-lg border border-producer-border bg-producer-bg-tertiary p-4">
      <div className="text-13 font-semibold text-producer-text-primary">Processing in background</div>
      <div className="text-12 text-producer-text-muted mt-1">
        Indexing/parsing can take a few minutes. You can close this window and come back later.
      </div>
      <div className="mt-3 space-y-2">
        {queuedJobs.map((job) => {
          const ui = jobStatusBadge[job.status] || jobStatusBadge.unknown;
          return (
            <div key={job.jobId} className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="text-12 text-producer-text-primary truncate">{job.fileName}</div>
                {job.message && (
                  <div className="text-11 text-producer-text-muted mt-0.5 line-clamp-2">{job.message}</div>
                )}
              </div>
              <div className={`px-2 py-1 rounded border text-11 font-semibold flex-shrink-0 ${ui.classes}`}>{ui.label}</div>
            </div>
          );
        })}
      </div>
    </div>
  );

  // Content that's shared between modal and embedded modes
  const content = (
    <>
      {/* Header */}
      <div className={`flex items-center justify-between ${embedded ? 'mb-6' : 'p-5 border-b border-producer-border sticky top-0 bg-producer-bg-secondary z-10'}`}>
        <div className="flex items-center gap-3">
          <Bookmark className="w-6 h-6 text-blue-400" />
          <h2 className={`${embedded ? 'text-24' : 'text-20'} font-bold text-producer-text-primary`}>
            Create or Add to Knowledge Base
          </h2>
        </div>
        <button
          onClick={onClose}
          className="p-2 hover:bg-producer-hover rounded-lg transition-colors"
          aria-label={embedded ? "Go back" : "Close modal"}
        >
          <X className="w-5 h-5 text-producer-text-muted" />
        </button>
      </div>

      {/* Content */}
      <div className={`${embedded ? '' : 'p-6'} space-y-6`}>
          {/* Step 1: Select or Create KB */}
          <div className="bg-producer-card rounded-lg border border-producer-border p-5">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-white font-bold text-14">
                1
              </div>
              <h3 className="text-15 font-bold text-producer-text-primary">
                Select or Create Knowledge Base
              </h3>
            </div>
            <p className="text-13 text-producer-text-secondary mb-4">
              Choose an existing KB to add content, or create a new one.
            </p>
            
            {/* KB Dropdown */}
            <div className="space-y-3">
              <div className="relative">
                <select
                  value={selectedKB}
                  onChange={(e) => {
                    const value = e.target.value;
                    setSelectedKB(value);

                    // Only sync to the shared KB selection when an actual KB id (or empty) is chosen.
                    // "create-new" is not a real KB id and should not clobber the current selection.
                    if (value === 'create-new') return;
                    onSelectedKbIdChange?.(value || null);
                  }}
                  className="w-full p-3 rounded-lg border border-producer-border bg-producer-bg-primary text-producer-text-primary text-14 appearance-none cursor-pointer hover:border-blue-500 transition-colors focus:outline-none focus:border-blue-500"
                >
                  <option value="">-- Select Knowledge Base --</option>
                  {knowledgeBases.map((kb: any) => (
                    <option key={kb.id} value={kb.id}>
                      {kb.display_name || kb.name} ({kb.total_videos || 0} videos, {kb.total_chunks || 0} chunks)
                    </option>
                  ))}
                  <option value="create-new">+ Create New Knowledge Base</option>
                </select>
                <div className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-producer-text-muted">
                  ▼
                </div>
              </div>
              
              {/* New KB Name Input */}
              {isCreatingNew && (
                <div>
                  <label className="block text-12 font-semibold mb-2 text-producer-text-secondary">
                    New Knowledge Base Name
                  </label>
                  <input
                    type="text"
                    value={newKBName}
                    onChange={(e) => setNewKBName(e.target.value)}
                    placeholder="e.g. AI Research Papers, History Lectures, etc."
                    className="w-full p-3 rounded-lg border border-producer-border bg-producer-bg-primary text-producer-text-primary text-13 placeholder-producer-text-muted focus:outline-none focus:border-blue-500"
                  />
                </div>
              )}
            </div>
          </div>

          {/* Step 2: Choose Source Type */}
          <div className="bg-producer-card rounded-lg border border-producer-border p-5">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-white font-bold text-14">
                2
              </div>
              <h3 className="text-15 font-bold text-producer-text-primary">
                Choose Source Type
              </h3>
            </div>
            <p className="text-13 text-producer-text-secondary mb-4">
              Select where you want to import content from.
            </p>

            {/* Source Type Buttons - Reordered: Audio/Video, Documents, YouTube */}
            <div className="grid grid-cols-3 gap-3">
              {/* Audio/Video */}
              <button
                onClick={() => setSourceType('audio-video')}
                className={`p-4 rounded-lg border-2 transition-all ${
                  sourceType === 'audio-video'
                    ? 'border-blue-500 bg-blue-500/10'
                    : 'border-producer-border bg-producer-bg-primary hover:border-blue-400'
                }`}
              >
                <Mic className="w-8 h-8 mx-auto mb-2 text-producer-text-secondary" />
                <div className="text-13 font-semibold text-producer-text-primary">Audio/Video</div>
              </button>

              {/* Documents */}
              <button
                onClick={() => setSourceType('pdfs')}
                className={`p-4 rounded-lg border-2 transition-all ${
                  sourceType === 'pdfs'
                    ? 'border-blue-500 bg-blue-500/10'
                    : 'border-producer-border bg-producer-bg-primary hover:border-blue-400'
                }`}
              >
                <FileText className="w-8 h-8 mx-auto mb-2 text-producer-text-secondary" />
                <div className="text-13 font-semibold text-producer-text-primary">Documents</div>
              </button>

              {/* YouTube */}
              <button
                onClick={() => setSourceType('youtube')}
                className={`p-4 rounded-lg border-2 transition-all ${
                  sourceType === 'youtube'
                    ? 'border-blue-500 bg-blue-500/10'
                    : 'border-producer-border bg-producer-bg-primary hover:border-blue-400'
                }`}
              >
                <Youtube className="w-8 h-8 mx-auto mb-2 text-producer-text-secondary" />
                <div className="text-13 font-semibold text-producer-text-primary">YouTube</div>
              </button>
            </div>
          </div>

          {/* Step 3: Add Content (YouTube) */}
          {sourceType === 'youtube' && (
            <div className="bg-producer-card rounded-lg border border-producer-border p-5">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-white font-bold text-14">
                  3
                </div>
                <h3 className="text-15 font-bold text-producer-text-primary">
                  Add YouTube Content
                </h3>
              </div>
              <p className="text-13 text-producer-text-secondary mb-4">
                Paste any YouTube URL (video, playlist, or channel). We&apos;ll automatically detect the type and download all transcripts.
              </p>

              {/* YouTube URL Input */}
              <div className="mb-4">
                <label className="block text-12 font-semibold mb-2 text-producer-text-secondary">
                  YouTube URL
                </label>
                <textarea
                  value={youtubeUrl}
                  onChange={(e) => setYoutubeUrl(e.target.value)}
                  placeholder="Paste YouTube URL here...

Examples:
• https://youtube.com/watch?v=sQdw9RKecO [single video]
• https://youtube.com/playlist?list=... [playlist]
• https://youtube.com/@channel [channel]"
                  className="w-full p-3 rounded-lg border border-producer-border bg-producer-bg-primary text-producer-text-primary text-13 placeholder-producer-text-muted resize-none h-32 focus:outline-none focus:border-blue-500"
                />
                <div className="text-11 text-producer-text-muted mt-2">
                  Supports single videos, playlists, and channels
                </div>
              </div>
              
              {/* Max Items Control (for playlists/channels) */}
              {youtubeUrl && detectYouTubeType(youtubeUrl) !== 'video' && (
                <div className="mb-4">
                  <label className="block text-12 font-semibold mb-2 text-producer-text-secondary">
                    Max Items to Process (Default: 5 for testing)
                  </label>
                  <input
                    type="number"
                    value={maxItems}
                    onChange={(e) => setMaxItems(Math.max(1, Math.min(50, parseInt(e.target.value) || 5)))}
                    min="1"
                    max="50"
                    className="w-full p-3 rounded-lg border border-producer-border bg-producer-bg-primary text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
                  />
                  <div className="text-11 text-producer-text-muted mt-2">
                    Detected: <span className="font-semibold text-yellow-500">{detectYouTubeType(youtubeUrl)}</span> - will process first {maxItems} items
                  </div>
                </div>
              )}

              {/* Options */}
              <div className="space-y-3 p-4 rounded-lg bg-blue-500/5 border border-blue-500/20">
                {/* Auto-analyze */}
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={autoAnalyze}
                    onChange={(e) => setAutoAnalyze(e.target.checked)}
                    className="w-5 h-5 rounded border-2 border-producer-border bg-producer-bg-primary checked:bg-blue-500 checked:border-blue-500 cursor-pointer"
                  />
                  <div>
                    <div className="text-13 font-semibold text-producer-text-primary">
                      Auto-analyze frameworks after download
                    </div>
                    <div className="text-11 text-producer-text-muted">
                      Automatically detect storytelling frameworks in transcripts
                    </div>
                  </div>
                </label>

                {/* High-quality only */}
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={highQualityOnly}
                    onChange={(e) => setHighQualityOnly(e.target.checked)}
                    className="w-5 h-5 rounded border-2 border-producer-border bg-producer-bg-primary checked:bg-blue-500 checked:border-blue-500 cursor-pointer"
                  />
                  <div>
                    <div className="text-13 font-semibold text-producer-text-primary">
                      Only include high-quality transcripts
                    </div>
                    <div className="text-11 text-producer-text-muted">
                      Skip auto-generated captions, use manual transcripts only
                    </div>
                  </div>
                </label>
              </div>
            </div>
          )}

          {/* Step 3: Add Content (Documents) */}
          {sourceType === 'pdfs' && (
            <div className="bg-producer-card rounded-lg border border-producer-border p-5">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-white font-bold text-14">
                  3
                </div>
                <h3 className="text-15 font-bold text-producer-text-primary">
                  Add Documents
                </h3>
              </div>
              <p className="text-13 text-producer-text-secondary mb-4">
                Upload documents (PDF, DOCX, TXT, MD) to extract content and add to your knowledge base.
              </p>

              {/* Upload Area */}
              <label className="border-2 border-dashed border-producer-border rounded-lg p-8 text-center hover:border-blue-500 transition-colors cursor-pointer bg-producer-bg-primary block">
                <FileText className="w-12 h-12 mx-auto mb-3 text-producer-text-muted" />
                <div className="text-14 font-semibold text-producer-text-primary mb-2">
                  Drop documents here or click to browse
                </div>
                <div className="text-12 text-producer-text-muted">
                  Supports PDF, DOCX, TXT, MD • Max 50MB per file
                </div>
                <input
                  type="file"
                  multiple
                  accept=".pdf,.docx,.txt,.md,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,text/markdown"
                  className="hidden"
                  onChange={(e) => {
                    setSelectedFiles(e.target.files);
                  }}
                />
              </label>

              {/* Show selected files */}
              {selectedFiles && selectedFiles.length > 0 && (
                <div className="mt-4 space-y-2">
                  <div className="text-12 font-semibold text-producer-text-secondary mb-2">
                    Selected Files:
                  </div>
                  {Array.from(selectedFiles).map((file, idx) => (
                    <div key={idx} className="flex items-center justify-between p-2 rounded bg-producer-bg-tertiary text-11">
                      <span className="text-producer-text-primary truncate flex-1">{file.name}</span>
                      <span className="text-producer-text-muted ml-2">{(file.size / (1024 * 1024)).toFixed(1)} MB</span>
                    </div>
                  ))}
                </div>
              )}

              {queuedJobsPanel}
            </div>
          )}

          {/* Note: Removed duplicate PDF section that was below audio/video section */}

          {/* Step 3: Add Content (Audio/Video) */}
          {sourceType === 'audio-video' && (
            <div className="bg-producer-card rounded-lg border border-producer-border p-5">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-white font-bold text-14">
                  3
                </div>
                <h3 className="text-15 font-bold text-producer-text-primary">
                  Add Audio/Video Files
                </h3>
              </div>
              <p className="text-13 text-producer-text-secondary mb-4">
                Upload audio or video files to transcribe with Whisper and add to your knowledge base. Supported formats: MP3, MP4, WAV, M4A, MOV.
              </p>

              {/* Upload Area */}
              <label className="border-2 border-dashed border-producer-border rounded-lg p-8 text-center hover:border-blue-500 transition-colors cursor-pointer bg-producer-bg-primary block">
                <Mic className="w-12 h-12 mx-auto mb-3 text-producer-text-muted" />
                <div className="text-14 font-semibold text-producer-text-primary mb-2">
                  {selectedFiles && selectedFiles.length > 0
                    ? `${selectedFiles.length} file${selectedFiles.length > 1 ? 's' : ''} selected`
                    : 'Drop audio/video files here or click to browse'}
                </div>
                <div className="text-12 text-producer-text-muted">
                  Supports: MP3, MP4, WAV, M4A, MOV • Max 500MB per file
                </div>
                <input
                  type="file"
                  multiple
                  accept=".mp3,.wav,.m4a,.mp4,.mov,audio/mpeg,audio/wav,audio/mp4,video/mp4,video/quicktime"
                  className="hidden"
                  onChange={(e) => {
                    // UX: allow selecting files anytime. The "Start Processing" button is already
                    // disabled until a KB is selected or a new KB name is provided.
                    setSelectedFiles(e.target.files);
                  }}
                />
              </label>

              {/* Show selected files */}
              {selectedFiles && selectedFiles.length > 0 && (
                <div className="mt-4 space-y-2">
                  <div className="text-12 font-semibold text-producer-text-secondary mb-2">
                    Selected Files:
                  </div>
                  {Array.from(selectedFiles).map((file, idx) => (
                    <div key={idx} className="flex items-center justify-between p-2 rounded bg-producer-bg-tertiary text-11">
                      <span className="text-producer-text-primary truncate flex-1">{file.name}</span>
                      <span className="text-producer-text-muted ml-2">{(file.size / (1024 * 1024)).toFixed(1)} MB</span>
                    </div>
                  ))}
                </div>
              )}

              {/* Options */}
              <div className="mt-4 space-y-3 p-4 rounded-lg bg-blue-500/5 border border-blue-500/20">
                {/* Auto-analyze */}
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={autoAnalyze}
                    onChange={(e) => setAutoAnalyze(e.target.checked)}
                    className="w-5 h-5 rounded border-2 border-producer-border bg-producer-bg-primary checked:bg-blue-500 checked:border-blue-500 cursor-pointer"
                  />
                  <div>
                    <div className="text-13 font-semibold text-producer-text-primary">
                      Auto-analyze frameworks after transcription
                    </div>
                    <div className="text-11 text-producer-text-muted">
                      Automatically detect storytelling frameworks in transcripts
                    </div>
                  </div>
                </label>
              </div>

              {queuedJobsPanel}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className={`${embedded ? 'mt-6 pt-6 border-t border-producer-border' : 'p-5 border-t border-producer-border sticky bottom-0 bg-producer-bg-secondary'}`}>
          {/* Error Message */}
          {error && (
            <div className="mb-3 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-13">
              <strong>Error:</strong> {error}
            </div>
          )}
          
          {/* Buttons */}
          <div className="flex items-center justify-end gap-3">
            <button
              onClick={onClose}
              disabled={uploading}
              className="px-6 py-2.5 rounded-lg text-14 font-semibold text-producer-text-primary hover:bg-producer-hover transition-colors disabled:opacity-50"
            >
              {embedded ? 'Back' : 'Cancel'}
            </button>
            <button
              onClick={handleStartProcessing}
              disabled={!canSubmit || uploading}
              className="px-6 py-2.5 rounded-lg text-14 font-semibold text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
            >
              {uploading && (
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              )}
              {uploading ? 'Processing...' : 'Start Processing'}
            </button>
          </div>
        </div>
      </>
  );

  // Embedded mode: render content directly without modal wrapper
  if (embedded) {
    return (
      <div className="max-w-4xl mx-auto">
        {content}
      </div>
    );
  }

  // Modal mode: wrap in modal overlay
  return (
    <div className="fixed inset-0 bg-black/70 z-[100] flex items-center justify-center p-4">
      <div className="bg-producer-bg-secondary rounded-xl border border-producer-border max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        {content}
      </div>
    </div>
  );
}
