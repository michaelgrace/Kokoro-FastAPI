"use client";

import StatusBadge, { type YTStatus } from "@/components/StatusBadge";
import toast from "@/lib/toast";
import { CircleX, Download, Eye, List, Sparkles } from "lucide-react";
import type { ReactNode, SetStateAction } from "react";
import { COMPOSER_API_KEYS, composerKbVideosKey, composerVideoRoute, composerVideoTranscriptRoute } from "../composer-boundary";
import GridColumnSelector, { getGridClasses } from "./GridColumnSelector";

type ChannelStat = {
  channel_name: string;
  video_count: number;
};

type SourceContentItem = {
  id: string;
  video_id: string;
  title: string;
  duration: string;
  created_at?: string | null;
  channel?: string;
  content_type?: "youtube" | "documents" | "audio" | "video";
  source_format?: string;
  yt_status?: YTStatus | null;
  yt_queue_position?: number | null;
  yt_failed_reason?: string | null;
};

type KbGeneratedContentItem = {
  id: string;
  title: string;
  type: string;
  word_count: number;
  kb_added_at: string;
  llm_used: string;
};

type KbGeneratedContentData = {
  items?: KbGeneratedContentItem[];
};

export type ComposerSourceContentViewProps = {
  searchQuery: string;
  setSearchQuery: (value: string) => void;

  contentTypeFilter: "all" | "youtube" | "documents" | "audio" | "video";
  setContentTypeFilter: (value: "all" | "youtube" | "documents" | "audio" | "video") => void;

  uniqueChannels: ChannelStat[];
  channelFilter: string | null;
  setChannelFilter: (value: string | null) => void;

  sortBy: "newest" | "oldest" | "title-az" | "title-za" | "duration-longest" | "duration-shortest";
  setSortBy: (value: "newest" | "oldest" | "title-az" | "title-za" | "duration-longest" | "duration-shortest") => void;

  contentLibraryView: "list" | "grid";
  setContentLibraryView: (value: "list" | "grid") => void;

  gridColumns: number;
  setGridColumns: (value: number) => void;

  videosLoading: boolean;
  videosError: unknown;
  videos: SourceContentItem[];
  paginatedVideos: SourceContentItem[];

  totalFilteredCount: number;
  totalVideosCount: number;
  selectedKbId: string | null;
  selectedKbName?: string | null;

  pageSize: number;
  setPageSize: (value: number) => void;

  selectedVideoIds: Set<string>;
  toggleSelectAll: () => void;
  toggleVideoSelection: (videoId: string) => void;

  clearSelection: () => void;
  handleBatchQueue: () => void;
  canQueue: boolean;
  queueableVideosCount: number;
  availableSlots: number;

  renderThumbnail: (video: SourceContentItem, size: "small" | "large") => ReactNode;
  stripEmojis: (value: string) => string;
  formatTimestamp: (value?: string | null) => string;

  onOpenTranscriptEditor: (videoId: string) => void;

  apiBaseUrl: string;
  mutate: (key: string) => unknown;

  totalPages: number;
  currentPage: number;
  setCurrentPage: (value: SetStateAction<number>) => void;

  kbGeneratedContentData: KbGeneratedContentData | undefined;
  onOpenScriptDetail: (scriptId: string) => void;
};

export default function ComposerSourceContentView({
  searchQuery,
  setSearchQuery,
  contentTypeFilter,
  setContentTypeFilter,
  uniqueChannels,
  channelFilter,
  setChannelFilter,
  sortBy,
  setSortBy,
  contentLibraryView,
  setContentLibraryView,
  gridColumns,
  setGridColumns,
  videosLoading,
  videosError,
  videos,
  paginatedVideos,
  totalFilteredCount,
  totalVideosCount,
  selectedKbId,
  selectedKbName,
  pageSize,
  setPageSize,
  selectedVideoIds,
  toggleSelectAll,
  toggleVideoSelection,
  clearSelection,
  handleBatchQueue,
  canQueue,
  queueableVideosCount,
  availableSlots,
  renderThumbnail,
  stripEmojis,
  formatTimestamp,
  onOpenTranscriptEditor,
  apiBaseUrl,
  mutate,
  totalPages,
  currentPage,
  setCurrentPage,
  kbGeneratedContentData,
  onOpenScriptDetail,
}: ComposerSourceContentViewProps) {
  const items = kbGeneratedContentData?.items ?? [];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-18 font-bold text-producer-text-primary flex items-center gap-2">
          Source Content
        </h2>
      </div>

      <div className="rounded-xl p-4 border border-producer-border">
        <div className="flex items-center gap-3">
          <div className="flex-1 relative">
            <input
              type="text"
              placeholder="Search by title, video ID, or channel..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full px-4 py-2 pr-10 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary placeholder-producer-text-muted text-13 focus:outline-none focus:border-blue-500"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery("")}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-producer-text-muted hover:text-producer-text-primary transition-colors"
                title="Clear search"
              >
                ✕
              </button>
            )}
          </div>

          {contentTypeFilter === "youtube" && uniqueChannels.length > 0 && (
            <select
              value={channelFilter || ""}
              onChange={(e) => setChannelFilter(e.target.value || null)}
              className="px-4 py-2 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
              title="Filter by YouTube channel"
            >
              <option value="">All Channels</option>
              {uniqueChannels.map((ch) => (
                <option key={ch.channel_name} value={ch.channel_name}>
                  {ch.channel_name} ({ch.video_count})
                </option>
              ))}
            </select>
          )}

          <select
            value={contentTypeFilter}
            onChange={(e) => {
              const next = e.target.value as ComposerSourceContentViewProps["contentTypeFilter"];
              setContentTypeFilter(next);
              if (next !== "youtube") {
                setChannelFilter(null);
              }
            }}
            className="px-4 py-2 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
          >
            <option value="all">All Types</option>
            <option value="youtube">YouTube</option>
            <option value="documents">Documents</option>
            <option value="audio">Audio</option>
            <option value="video">Video</option>
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as ComposerSourceContentViewProps["sortBy"])}
            className="px-4 py-2 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="title-az">Title A-Z</option>
            <option value="title-za">Title Z-A</option>
            <option value="duration-longest">Duration: Longest</option>
            <option value="duration-shortest">Duration: Shortest</option>
          </select>

          <div className="flex gap-1 p-1 rounded-lg border border-producer-border">
            <button
              onClick={() => setContentLibraryView("list")}
              className={`px-3 py-1.5 rounded transition-all flex items-center gap-1.5 ${
                contentLibraryView === "list"
                  ? "bg-producer-input text-producer-text-primary"
                  : "text-producer-text-muted hover:text-producer-text-primary"
              }`}
              title="List view"
            >
              <List className="w-4 h-4" />
            </button>

            <GridColumnSelector
              value={gridColumns}
              onChange={setGridColumns}
              onActivate={() => setContentLibraryView("grid")}
              isActive={contentLibraryView === "grid"}
              minColumns={2}
              maxColumns={5}
            />
          </div>
        </div>

        <div className="flex items-center justify-between mt-3 text-12 text-producer-text-muted">
          <div className="flex items-center gap-3">
            {videosLoading ? (
              <span>Loading...</span>
            ) : (
              <>
                <span className="flex items-center gap-1.5">
                  Showing {paginatedVideos.length} of {totalFilteredCount}
                  {selectedKbId && totalFilteredCount !== totalVideosCount && (
                    <span> ({totalVideosCount} total)</span>
                  )}
                </span>
                <span>|</span>
                <span className="flex items-center gap-1.5">
                  ~
                  {videos.reduce((acc, v) => {
                    const [min] = v.duration.split(":").map(Number);
                    return acc + (min || 0);
                  }, 0)}{" "}
                  min
                </span>
              </>
            )}
          </div>
          <div className="flex items-center gap-2">
            <span>Show:</span>
            <select
              value={pageSize}
              onChange={(e) => setPageSize(Number(e.target.value))}
              className="px-2 py-1 rounded border border-producer-border bg-producer-bg-secondary text-producer-text-primary text-11 focus:outline-none focus:border-blue-500"
            >
              <option value={10}>10</option>
              <option value={25}>25</option>
              <option value={50}>50</option>
            </select>
            <span>per page</span>
          </div>
        </div>
      </div>

      {contentTypeFilter === "youtube" && selectedVideoIds.size > 0 && (
        <div className="flex items-center justify-between px-4 py-3 bg-blue-500/10 border border-blue-500/30 rounded-lg mb-4">
          <span className="text-13 text-producer-text-primary">
            {selectedVideoIds.size} selected | {queueableVideosCount} can be queued
            {availableSlots < queueableVideosCount && (
              <span className="text-amber-400 ml-2">
                (only {availableSlots} slot{availableSlots !== 1 ? "s" : ""} available)
              </span>
            )}
          </span>
          <div className="flex gap-2">
            <button
              onClick={clearSelection}
              className="px-3 py-1.5 rounded text-12 text-producer-text-primary hover:bg-producer-hover transition-colors"
            >
              Clear Selection
            </button>
            <button
              onClick={handleBatchQueue}
              disabled={!canQueue}
              className="px-4 py-1.5 rounded bg-blue-500 text-white text-12 font-semibold hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              Add to Queue ({Math.min(queueableVideosCount, availableSlots)})
            </button>
          </div>
        </div>
      )}

      {contentLibraryView === "list" ? (
        <div className="rounded-xl border border-producer-border bg-producer-card overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="border-b border-producer-border bg-producer-bg-tertiary">
                {contentTypeFilter === "youtube" && (
                  <th className="px-4 py-3 w-[50px]">
                    <input
                      type="checkbox"
                      checked={selectedVideoIds.size === videos.length && videos.length > 0}
                      onChange={toggleSelectAll}
                      className="w-4 h-4 rounded border-producer-border bg-producer-bg-primary cursor-pointer"
                      title="Select all videos"
                    />
                  </th>
                )}
                <th
                  className={`text-left px-4 py-3 text-11 uppercase tracking-wider font-bold text-producer-text-secondary ${
                    contentTypeFilter === "youtube" ? "w-[45%]" : "w-[50%]"
                  }`}
                >
                  Content
                </th>
                <th
                  className="text-left px-4 py-3 text-11 uppercase tracking-wider font-bold text-producer-text-secondary w-[10%]"
                >
                  Duration
                </th>
                <th
                  className="text-left px-4 py-3 text-11 uppercase tracking-wider font-bold text-producer-text-secondary w-[15%]"
                >
                  Added
                </th>
                <th
                  className="text-left px-4 py-3 text-11 uppercase tracking-wider font-bold text-producer-text-secondary w-[25%]"
                >
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {videosLoading ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-13 text-producer-text-muted">
                    Loading videos...
                  </td>
                </tr>
              ) : videosError ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-13 text-red-400">
                    Failed to load videos
                  </td>
                </tr>
              ) : paginatedVideos.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-13 text-producer-text-muted">
                    No videos match your filters
                  </td>
                </tr>
              ) : null}

              {paginatedVideos.map((video) => (
                <tr
                  key={video.id}
                  className="border-b border-producer-border hover:bg-producer-bg-tertiary/50 transition-colors"
                >
                  {contentTypeFilter === "youtube" && (
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={selectedVideoIds.has(video.video_id)}
                        onChange={() => toggleVideoSelection(video.video_id)}
                        disabled={video.yt_status === "in_kb"}
                        className="w-4 h-4 rounded border-producer-border bg-producer-bg-primary cursor-pointer disabled:opacity-30 disabled:cursor-not-allowed"
                      />
                    </td>
                  )}

                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      {renderThumbnail(video, "small")}

                      <div className="flex-1 min-w-0 max-w-[400px]">
                        <div className="flex items-center gap-2 mb-1">
                          <div
                            className="text-13 font-semibold text-producer-text-primary truncate"
                            title={video.title}
                          >
                            {stripEmojis(video.title)}
                          </div>
                        </div>

                        <div className="flex items-center gap-2">
                          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full border text-11 font-semibold bg-producer-bg-tertiary text-producer-text-muted border-producer-border">
                            {video.video_id.substring(0, 11)}
                          </span>

                          {video.yt_status && (
                            <StatusBadge
                              status={video.yt_status}
                              queuePosition={video.yt_queue_position}
                              failedReason={video.yt_failed_reason}
                              compact={true}
                            />
                          )}
                        </div>
                      </div>
                    </div>
                  </td>

                  <td className="px-4 py-3">
                    <span className="text-13 text-producer-text-primary">{video.duration}</span>
                  </td>

                  <td className="px-4 py-3">
                    <div className="text-13 text-producer-text-primary">{formatTimestamp(video.created_at)}</div>
                  </td>

                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <button
                        className="p-1.5 rounded hover:bg-blue-500/10 transition-colors"
                        title="View Content"
                        onClick={() => onOpenTranscriptEditor(video.video_id)}
                      >
                        <Eye size={18} className="text-blue-400" />
                      </button>

                      {video.content_type === "documents" && (
                        <button
                          className="p-1.5 rounded hover:bg-producer-hover transition-colors"
                          title="Download file"
                          onClick={(e) => {
                            e.stopPropagation();
                            window.open(composerVideoTranscriptRoute(video.video_id), "_blank", "noopener,noreferrer");
                          }}
                        >
                          <Download size={18} className="text-producer-text-muted" />
                        </button>
                      )}

                      <button
                        className="p-1.5 rounded hover:bg-red-500/10 transition-colors"
                        title="Delete permanently"
                        onClick={async () => {
                          if (
                            !confirm(
                              `Permanently delete "${video.title}"?\n\nThis will remove it from the database and all knowledge bases.`
                            )
                          )
                            return;

                          try {
                            const res = await fetch(composerVideoRoute(video.video_id, apiBaseUrl), {
                              method: "DELETE",
                            });
                            if (!res.ok) throw new Error("Delete failed");

                            if (selectedKbId) {
                              mutate(composerKbVideosKey(selectedKbId));
                            } else {
                              mutate(COMPOSER_API_KEYS.allVideosList);
                            }

                            // Update KB counts (sidebar + selectors)
                            mutate(COMPOSER_API_KEYS.knowledgeBasesList);

                            toast.success("Content deleted successfully");
                          } catch (error) {
                            console.error("Delete error:", error);
                            toast.error("Failed to delete content");
                          }
                        }}
                      >
                        <CircleX size={16} className="text-red-400" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="rounded-xl p-5 border border-producer-border bg-producer-card">
          {videosLoading ? (
            <div className="text-center py-8 text-13 text-producer-text-muted">Loading videos...</div>
          ) : videosError ? (
            <div className="text-center py-8 text-13 text-red-400">Failed to load videos</div>
          ) : paginatedVideos.length === 0 ? (
            <div className="text-center py-8 text-13 text-producer-text-muted">No videos match your filters</div>
          ) : (
            <div className={`grid ${getGridClasses(gridColumns)} gap-4`}>
              {paginatedVideos.map((video) => (
                <div
                  key={video.id}
                  className="rounded-lg border border-producer-border bg-producer-bg-secondary overflow-hidden hover:border-blue-500 transition-all group flex flex-col relative"
                >
                  {contentTypeFilter === "youtube" && (
                    <div className="absolute top-2 left-2 z-10">
                      <input
                        type="checkbox"
                        checked={selectedVideoIds.has(video.video_id)}
                        onChange={() => toggleVideoSelection(video.video_id)}
                        disabled={video.yt_status === "in_kb"}
                        className="w-5 h-5 rounded border-2 border-white/80 bg-black/50 cursor-pointer disabled:opacity-30 disabled:cursor-not-allowed shadow-lg"
                        onClick={(e) => e.stopPropagation()}
                      />
                    </div>
                  )}

                  {renderThumbnail(video, "large")}

                  <div className="p-3 flex flex-col flex-1">
                    <div className="flex items-start gap-2 mb-1">
                      <h4
                        className="flex-1 text-13 font-semibold text-producer-text-primary line-clamp-2 group-hover:text-blue-400 transition-colors overflow-hidden"
                        title={video.title}
                      >
                        {stripEmojis(video.title)}
                      </h4>
                    </div>

                    {video.yt_status && (
                      <div className="flex items-center gap-2 mb-2">
                        <StatusBadge
                          status={video.yt_status}
                          queuePosition={video.yt_queue_position}
                          failedReason={video.yt_failed_reason}
                          compact={true}
                        />
                      </div>
                    )}

                    <div className="flex items-center gap-4 pt-3 mt-auto text-12 leading-none">
                      <span className="text-producer-text-muted truncate flex-1" title={video.channel}>
                        {video.channel}
                      </span>
                      <span className="text-producer-text-secondary whitespace-nowrap">
                        {formatTimestamp(video.created_at)}
                      </span>
                      <button
                        className="flex items-center justify-center hover:text-blue-300 transition-colors"
                        onClick={() => onOpenTranscriptEditor(video.video_id)}
                        title="View details"
                      >
                        <Eye size={18} className="text-blue-400" />
                      </button>

                      {video.content_type === "documents" && (
                        <button
                          className="flex items-center justify-center hover:text-producer-text-primary transition-colors"
                          onClick={(e) => {
                            e.stopPropagation();
                            window.open(composerVideoTranscriptRoute(video.video_id), "_blank", "noopener,noreferrer");
                          }}
                          title="Download file"
                        >
                          <Download size={18} className="text-producer-text-muted" />
                        </button>
                      )}

                      <button
                        className="flex items-center justify-center hover:text-red-300 transition-colors"
                        title="Delete permanently"
                        onClick={async () => {
                          if (
                            !confirm(
                              `Delete "${video.title}"?\n\nThis will remove it from the database and all knowledge bases.`
                            )
                          )
                            return;

                          try {
                            const res = await fetch(composerVideoRoute(video.video_id, apiBaseUrl), {
                              method: "DELETE",
                            });
                            if (!res.ok) throw new Error("Delete failed");

                            if (selectedKbId) {
                              mutate(composerKbVideosKey(selectedKbId));
                            } else {
                              mutate(COMPOSER_API_KEYS.allVideosList);
                            }

                            // Update KB counts (sidebar + selectors)
                            mutate(COMPOSER_API_KEYS.knowledgeBasesList);

                            toast.success("Content deleted successfully");
                          } catch (error) {
                            console.error("Delete error:", error);
                            toast.error("Failed to delete content");
                          }
                        }}
                      >
                        <CircleX size={18} className="text-red-400" />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2 mt-4">
          <button
            onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
            disabled={currentPage === 1}
            className="px-4 py-2 rounded-lg border border-producer-border bg-producer-card text-producer-text-primary text-13 font-semibold hover:border-blue-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            ← Previous
          </button>

          <div className="flex items-center gap-1">
            {[...Array(totalPages)].map((_, i) => {
              const page = i + 1;
              if (
                page === 1 ||
                page === totalPages ||
                (page >= currentPage - 1 && page <= currentPage + 1)
              ) {
                return (
                  <button
                    key={page}
                    onClick={() => setCurrentPage(() => page)}
                    className={`px-3 py-2 rounded-lg text-13 font-semibold transition-colors ${
                      currentPage === page
                        ? "bg-blue-500 text-white"
                        : "border border-producer-border bg-producer-card text-producer-text-primary hover:border-blue-500"
                    }`}
                  >
                    {page}
                  </button>
                );
              } else if (page === currentPage - 2 || page === currentPage + 2) {
                return (
                  <span key={page} className="px-2 text-producer-text-muted">
                    ...
                  </span>
                );
              }
              return null;
            })}
          </div>

          <button
            onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
            disabled={currentPage === totalPages}
            className="px-4 py-2 rounded-lg border border-producer-border bg-producer-card text-producer-text-primary text-13 font-semibold hover:border-blue-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next →
          </button>
        </div>
      )}

      {selectedKbId && items.length > 0 && (
        <div className="mt-6">
          <div className="flex items-center gap-2 mb-3">
            <Sparkles size={16} className="text-white" />
            <h3 className="text-14 font-semibold text-producer-text-primary">
              Generated Content added to {selectedKbName || 'this Knowledge Base'}
            </h3>
          </div>
          <div className="rounded-xl border border-producer-border bg-producer-card overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="border-b border-producer-border bg-producer-bg-tertiary">
                  <th className="px-4 py-3 text-left text-12 font-semibold text-producer-text-secondary uppercase tracking-wider">
                    Title
                  </th>
                  <th className="px-4 py-3 text-left text-12 font-semibold text-producer-text-secondary uppercase tracking-wider">
                    Type
                  </th>
                  <th className="px-4 py-3 text-left text-12 font-semibold text-producer-text-secondary uppercase tracking-wider">
                    Words
                  </th>
                  <th className="px-4 py-3 text-left text-12 font-semibold text-producer-text-secondary uppercase tracking-wider">
                    Added
                  </th>
                  <th className="px-4 py-3 text-left text-12 font-semibold text-producer-text-secondary uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr
                    key={item.id}
                    className="border-b border-producer-border hover:bg-producer-bg-tertiary/50 transition-colors"
                  >
                    <td className="px-4 py-3">
                      <div
                        className="text-13 font-semibold text-producer-text-primary truncate max-w-[300px]"
                        title={item.title}
                      >
                        {item.title}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full border text-11 font-semibold bg-purple-500/10 text-purple-400 border-purple-500/30">
                        {item.type === "kb_script" ? "KB Script" : item.type === "rewrite" ? "Rewrite" : item.type}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-13 text-producer-text-primary">{item.word_count}</span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-13 text-producer-text-primary">{formatTimestamp(item.kb_added_at)}</span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <button
                          className="p-1.5 rounded hover:bg-blue-500/10 transition-colors"
                          title="View Content"
                          onClick={() => onOpenScriptDetail(item.id)}
                        >
                          <Eye size={18} className="text-blue-400" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
