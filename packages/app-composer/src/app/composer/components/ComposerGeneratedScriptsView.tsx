"use client";

import { Check, CircleX, Eye, List, Pencil, Sparkles, X } from "lucide-react";
import { COMPOSER_API_KEYS, composerContentRoute } from "../composer-boundary";
import GridColumnSelector, { getGridClasses } from "./GridColumnSelector";

type GeneratedScript = any;

type Props = {
  scriptSearchQuery: string;
  setScriptSearchQuery: (value: string) => void;

  scriptLlmFilter: string;
  setScriptLlmFilter: (value: string) => void;
  availableLlmModels: string[];

  scriptSortBy: any;
  setScriptSortBy: (value: any) => void;

  contentLibraryView: "list" | "grid";
  setContentLibraryView: (value: "list" | "grid") => void;
  gridColumns: number;
  setGridColumns: (value: number) => void;

  paginatedScripts: GeneratedScript[];
  filteredAndSortedScripts: GeneratedScript[];
  generatedScripts: GeneratedScript[];
  scriptsLoading: boolean;

  scriptsPageSize: number;
  setScriptsPageSize: (value: number) => void;
  scriptsCurrentPage: number;
  setScriptsCurrentPage: (updater: number | ((prev: number) => number)) => void;
  scriptsTotalPages: number;

  editingTitleId: string | null;
  editingTitleValue: string;
  setEditingTitleId: (value: string | null) => void;
  setEditingTitleValue: (value: string) => void;
  handleSaveTitle: (scriptId: string, title: string) => void;

  formatTimestamp: (value: any) => string;
  renderScriptThumbnail: (script: GeneratedScript, size: "small" | "large") => React.ReactNode;

  setSelectedScriptId: (value: string | null) => void;
  setCurrentView: (value: any) => void;

  API_BASE_URL: string;
  mutateContentList: (key: string) => void;
  toast: any;

  selectedKbId: string | null;
  kbGeneratedContentData: any;
};

export default function ComposerGeneratedScriptsView({
  scriptSearchQuery,
  setScriptSearchQuery,
  scriptLlmFilter,
  setScriptLlmFilter,
  availableLlmModels,
  scriptSortBy,
  setScriptSortBy,
  contentLibraryView,
  setContentLibraryView,
  gridColumns,
  setGridColumns,
  paginatedScripts,
  filteredAndSortedScripts,
  generatedScripts,
  scriptsLoading,
  scriptsPageSize,
  setScriptsPageSize,
  scriptsCurrentPage,
  setScriptsCurrentPage,
  scriptsTotalPages,
  editingTitleId,
  editingTitleValue,
  setEditingTitleId,
  setEditingTitleValue,
  handleSaveTitle,
  formatTimestamp,
  renderScriptThumbnail,
  setSelectedScriptId,
  setCurrentView,
  mutateContentList,
  toast,
  selectedKbId,
  kbGeneratedContentData,
}: Props) {
  return (
    <>
      {/* Scripts Library - Same structure as Content Library */}
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <h2 className="text-18 font-bold text-producer-text-primary flex items-center gap-2">
            Generated Content
          </h2>
        </div>

        {/* Filters and Controls - matching Source Content style */}
        <div className="rounded-xl p-4 border border-producer-border">
          <div className="flex items-center gap-3">
            {/* Search with clear button */}
            <div className="flex-1 relative">
              <input
                type="text"
                placeholder="Search scripts..."
                value={scriptSearchQuery}
                onChange={(e) => setScriptSearchQuery(e.target.value)}
                className="w-full px-4 py-2 pr-10 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary placeholder-producer-text-muted text-13 focus:outline-none focus:border-blue-500"
              />
              {scriptSearchQuery && (
                <button
                  onClick={() => setScriptSearchQuery("")}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-producer-text-muted hover:text-producer-text-primary transition-colors"
                  title="Clear search"
                >
                  ✕
                </button>
              )}
            </div>

            {/* LLM Model Filter */}
            <select
              value={scriptLlmFilter}
              onChange={(e) => setScriptLlmFilter(e.target.value)}
              className="px-4 py-2 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
            >
              <option value="all">All Models</option>
              {availableLlmModels.map((model) => (
                <option key={model} value={model}>
                  {model}
                </option>
              ))}
            </select>

            {/* Sort */}
            <select
              value={scriptSortBy}
              onChange={(e) => setScriptSortBy(e.target.value as any)}
              className="px-4 py-2 rounded-lg border border-producer-border bg-producer-input text-producer-text-primary text-13 focus:outline-none focus:border-blue-500"
            >
              <option value="newest">Newest First</option>
              <option value="oldest">Oldest First</option>
              <option value="title-az">Title A-Z</option>
              <option value="title-za">Title Z-A</option>
              <option value="wordcount-high">Word Count: Highest</option>
              <option value="wordcount-low">Word Count: Lowest</option>
            </select>

            {/* View Toggle - matching Source Content style */}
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
              {/* Grid view with column selector */}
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

          {/* Stats line with pagination - matching Source Content style */}
          <div className="flex items-center justify-between mt-3 text-12 text-producer-text-muted">
            <div className="flex items-center gap-3">
              <span>
                Showing {paginatedScripts.length} of {filteredAndSortedScripts.length}
                {(scriptSearchQuery || scriptLlmFilter !== "all") && ` (${generatedScripts.length} total)`}
              </span>
              <span>|</span>
              <span>
                ~
                {filteredAndSortedScripts
                  .reduce((acc: number, s: any) => acc + (s.word_count || 0), 0)
                  .toLocaleString()} words
              </span>
            </div>
            <div className="flex items-center gap-2">
              <span>Show:</span>
              <select
                value={scriptsPageSize}
                onChange={(e) => {
                  setScriptsPageSize(Number(e.target.value));
                  setScriptsCurrentPage(1);
                }}
                className="px-2 py-1 rounded border border-producer-border bg-producer-bg-secondary text-producer-text-primary text-11 focus:outline-none focus:border-blue-500"
              >
                <option value={10}>10</option>
                <option value={25}>25</option>
                <option value={50}>50</option>
                <option value={100}>100</option>
              </select>
              <span>per page</span>
            </div>
          </div>
        </div>

        {/* Scripts List/Grid */}
        {contentLibraryView === "list" ? (
          /* LIST VIEW - Table format matching Content Library */
          <div className="rounded-xl border border-producer-border bg-producer-card overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="border-b border-producer-border bg-producer-bg-tertiary">
                  {/* OBSOLETE: style={{ width: '50%' }} */}
                  <th className="text-left px-4 py-3 text-11 uppercase tracking-wider font-bold text-producer-text-secondary w-1/2">
                    Content
                  </th>
                  {/* OBSOLETE: style={{ width: '10%' }} */}
                  <th className="text-left px-4 py-3 text-11 uppercase tracking-wider font-bold text-producer-text-secondary w-[10%]">
                    Words
                  </th>
                  {/* OBSOLETE: style={{ width: '15%' }} */}
                  <th className="text-left px-4 py-3 text-11 uppercase tracking-wider font-bold text-producer-text-secondary w-[15%]">
                    Added
                  </th>
                  {/* OBSOLETE: style={{ width: '25%' }} */}
                  <th className="text-left px-4 py-3 text-11 uppercase tracking-wider font-bold text-producer-text-secondary w-1/4">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {scriptsLoading ? (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-13 text-producer-text-muted">
                      Loading scripts...
                    </td>
                  </tr>
                ) : filteredAndSortedScripts.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-13 text-producer-text-muted">
                      {generatedScripts.length === 0
                        ? "Generate your first script using the form above"
                        : "No scripts match your filters"}
                    </td>
                  </tr>
                ) : null}
                {paginatedScripts.map((script) => (
                  <tr
                    key={script.id}
                    className="border-b border-producer-border hover:bg-producer-bg-tertiary/50 transition-colors cursor-pointer"
                    onClick={() => {
                      setSelectedScriptId(script.id);
                      setCurrentView("script-detail");
                    }}
                  >
                    {/* Content column with LLM badge + title + ID */}
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        {/* LLM Badge (matches file extension style) */}
                        {renderScriptThumbnail(script, "small")}

                        {/* Title + metadata */}
                        {/* OBSOLETE: style={{ maxWidth: '400px' }} */}
                        <div className="flex-1 min-w-0 max-w-[400px]">
                          <div className="flex items-center gap-2 mb-1 group/title">
                            {editingTitleId === script.id ? (
                              /* EDITING MODE */
                              <div className="flex items-center gap-1 flex-1">
                                <input
                                  type="text"
                                  value={editingTitleValue}
                                  onChange={(e) => setEditingTitleValue(e.target.value)}
                                  onKeyDown={(e) => {
                                    if (e.key === "Enter") {
                                      handleSaveTitle(script.id, editingTitleValue);
                                    } else if (e.key === "Escape") {
                                      setEditingTitleId(null);
                                      setEditingTitleValue("");
                                    }
                                  }}
                                  onClick={(e) => e.stopPropagation()}
                                  className="flex-1 px-2 py-1 text-13 font-semibold bg-producer-bg-secondary border border-blue-500 rounded text-producer-text-primary focus:outline-none focus:ring-1 focus:ring-blue-500"
                                  autoFocus
                                />
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    handleSaveTitle(script.id, editingTitleValue);
                                  }}
                                  className="p-1 hover:bg-green-500/20 rounded text-green-400"
                                  title="Save (Enter)"
                                >
                                  <Check size={14} />
                                </button>
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setEditingTitleId(null);
                                    setEditingTitleValue("");
                                  }}
                                  className="p-1 hover:bg-red-500/20 rounded text-red-400"
                                  title="Cancel (Esc)"
                                >
                                  <X size={14} />
                                </button>
                              </div>
                            ) : (
                              /* DISPLAY MODE */
                              <>
                                {/* OBSOLETE: inline overflow/textOverflow/whiteSpace style */}
                                <div
                                  className="text-13 font-semibold text-producer-text-primary flex-1 truncate"
                                  title={script.title}
                                >
                                  {script.title}
                                </div>
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setEditingTitleId(script.id);
                                    setEditingTitleValue(script.title);
                                  }}
                                  className="opacity-0 group-hover/title:opacity-100 p-1 hover:bg-blue-500/20 rounded text-blue-400 transition-opacity"
                                  title="Edit title"
                                >
                                  <Pencil size={12} />
                                </button>
                              </>
                            )}
                          </div>
                          {/* Script ID badge */}
                          <div className="flex items-center gap-2">
                            <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full border text-11 font-semibold bg-producer-bg-tertiary text-producer-text-muted border-producer-border">
                              {script.id.substring(0, 8)}
                            </span>
                          </div>
                        </div>
                      </div>
                    </td>

                    {/* Words column */}
                    <td className="px-4 py-3">
                      <span className="text-13 text-producer-text-primary">{script.word_count}</span>
                    </td>

                    {/* Added column */}
                    <td className="px-4 py-3">
                      <div className="text-13 text-producer-text-primary">
                        {formatTimestamp(script.created_at)}
                      </div>
                    </td>

                    {/* Actions column */}
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <button
                          className="p-1.5 rounded hover:bg-blue-500/10 transition-colors"
                          title="View Content"
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedScriptId(script.id);
                            setCurrentView("script-detail");
                          }}
                        >
                          <Eye size={18} className="text-blue-400" />
                        </button>
                        <button
                          className="p-1.5 rounded hover:bg-red-500/10 transition-colors"
                          title="Delete permanently"
                          onClick={async (e) => {
                            e.stopPropagation();
                            if (
                              !confirm(
                                `Permanently delete "${script.title}"?\n\nThis will remove it from the database.`
                              )
                            )
                              return;

                            try {
                                  const res = await fetch(composerContentRoute(script.id), {
                                    method: "DELETE",
                                  });
                                  if (!res.ok) {
                                    const errorText = await res.text().catch(() => "");
                                    throw new Error(errorText || `Delete failed (${res.status})`);
                                  }

                              mutateContentList(COMPOSER_API_KEYS.contentList);
                              toast.success("Script deleted successfully");
                            } catch (error) {
                              console.error("Delete error:", error);
                              toast.error("Failed to delete script");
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
          /* GRID VIEW - Thumbnail cards (same for both) */
          <div className="rounded-xl p-5 border border-producer-border bg-producer-card">
            {scriptsLoading ? (
              <div className="text-center py-8 text-13 text-producer-text-muted">Loading scripts...</div>
            ) : filteredAndSortedScripts.length === 0 ? (
              <div className="text-center py-8 text-13 text-producer-text-muted">
                {generatedScripts.length === 0
                  ? "Generate your first script using the form above"
                  : "No scripts match your filters"}
              </div>
            ) : (
              <div className={`grid ${getGridClasses(gridColumns)} gap-4`}>
                {paginatedScripts.map((script) => (
                  <div
                    key={script.id}
                    onClick={() => {
                      setSelectedScriptId(script.id);
                      setCurrentView("script-detail");
                    }}
                    className="rounded-lg border border-producer-border bg-producer-bg-secondary overflow-hidden hover:border-blue-500 transition-all group flex flex-col relative cursor-pointer"
                  >
                    {/* LLM Badge as "thumbnail" */}
                    {renderScriptThumbnail(script, "large")}

                    {/* Content */}
                    <div className="p-3 flex-1">
                      {/* Title */}
                      <div
                        className="text-13 font-semibold text-producer-text-primary mb-2 line-clamp-2"
                        title={script.title}
                      >
                        {script.title}
                      </div>

                      {/* Metadata */}
                      <div className="flex items-center gap-2 text-11 text-producer-text-muted">
                        <span>{script.word_count} words</span>
                        <span>•</span>
                        <span>{formatTimestamp(script.created_at)}</span>
                      </div>
                    </div>

                    {/* Delete button - bottom-right corner (matching Source Content) */}
                    <button
                      onClick={async (e) => {
                        e.stopPropagation();
                        if (
                          !confirm(
                            `Permanently delete "${script.title}"?\n\nThis will remove it from the database.`
                          )
                        )
                          return;

                        try {
                          const res = await fetch(composerContentRoute(script.id), {
                            method: "DELETE",
                          });
                          if (!res.ok) {
                            const errorText = await res.text().catch(() => "");
                            throw new Error(errorText || `Delete failed (${res.status})`);
                          }

                          mutateContentList(COMPOSER_API_KEYS.contentList);
                          toast.success("Script deleted successfully");
                        } catch (error) {
                          console.error("Delete error:", error);
                          toast.error(
                            error instanceof Error ? error.message : "Failed to delete script"
                          );
                        }
                      }}
                      className="absolute bottom-2 right-2 p-1.5 rounded hover:bg-red-500/10 transition-colors z-10"
                      title="Delete permanently"
                    >
                      <CircleX size={18} className="text-red-400" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Pagination Controls for Scripts */}
        {scriptsTotalPages > 1 && (
          <div className="flex items-center justify-center gap-2 mt-4">
            <button
              onClick={() => setScriptsCurrentPage((p: number) => Math.max(1, p - 1))}
              disabled={scriptsCurrentPage === 1}
              className="px-4 py-2 rounded-lg border border-producer-border bg-producer-card text-producer-text-primary text-13 font-semibold hover:border-blue-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Previous
            </button>
            <div className="flex items-center gap-1">
              {[...Array(scriptsTotalPages)].map((_, i) => {
                const page = i + 1;
                // Show first, last, current, and pages around current
                if (
                  page === 1 ||
                  page === scriptsTotalPages ||
                  (page >= scriptsCurrentPage - 1 && page <= scriptsCurrentPage + 1)
                ) {
                  return (
                    <button
                      key={page}
                      onClick={() => setScriptsCurrentPage(page)}
                      className={`px-3 py-2 rounded-lg text-13 font-semibold transition-colors ${
                        scriptsCurrentPage === page
                          ? "bg-blue-600 text-white"
                          : "border border-producer-border bg-producer-card text-producer-text-primary hover:border-blue-500"
                      }`}
                    >
                      {page}
                    </button>
                  );
                } else if (page === scriptsCurrentPage - 2 || page === scriptsCurrentPage + 2) {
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
              onClick={() =>
                setScriptsCurrentPage((p: number) => Math.min(scriptsTotalPages, p + 1))
              }
              disabled={scriptsCurrentPage === scriptsTotalPages}
              className="px-4 py-2 rounded-lg border border-producer-border bg-producer-card text-producer-text-primary text-13 font-semibold hover:border-blue-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Next
            </button>
          </div>
        )}
      </div>

      {/* Generated Content in KB - Show AI-generated scripts that were added to this KB */}
      {selectedKbId && kbGeneratedContentData?.items && kbGeneratedContentData.items.length > 0 && (
        <div className="mt-6">
          <div className="flex items-center gap-2 mb-3">
            <Sparkles size={16} className="text-purple-400" />
            <h3 className="text-14 font-semibold text-producer-text-primary">
              Generated Content ({kbGeneratedContentData.items.length})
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
                {kbGeneratedContentData.items.map(
                  (item: {
                    id: string;
                    title: string;
                    type: string;
                    word_count: number;
                    kb_added_at: string;
                    llm_used: string;
                  }) => (
                    <tr
                      key={item.id}
                      className="border-b border-producer-border hover:bg-producer-bg-tertiary/50 transition-colors"
                    >
                      <td className="px-4 py-3">
                        {/* OBSOLETE: style={{ maxWidth: '300px' }} */}
                        <div
                          className="text-13 font-semibold text-producer-text-primary truncate max-w-[300px]"
                          title={item.title}
                        >
                          {item.title}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full border text-11 font-semibold bg-purple-500/10 text-purple-400 border-purple-500/30">
                          {item.type === "kb_script"
                            ? "KB Script"
                            : item.type === "rewrite"
                              ? "Rewrite"
                              : item.type}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-13 text-producer-text-primary">{item.word_count}</span>
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-13 text-producer-text-primary">
                          {formatTimestamp(item.kb_added_at)}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <button
                            className="p-1.5 rounded hover:bg-blue-500/10 transition-colors"
                            title="View Content"
                            onClick={() => {
                              setSelectedScriptId(item.id);
                              setCurrentView("script-detail");
                            }}
                          >
                            <Eye size={18} className="text-blue-400" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  );
}
