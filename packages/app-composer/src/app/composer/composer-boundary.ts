export const COMPOSER_APP_ID = 'composer';

export const COMPOSER_CHROME_STORAGE_KEYS = {
  simpleView: 'composer-simple-view',
  leftExpanded: 'composer-sidebar-left',
  rightExpanded: 'composer-sidebar-right',
} as const;

export const COMPOSER_WORKSPACE_STORAGE_KEYS = {
  currentView: 'composer-current-view',
  libraryView: 'composer-library-view',
  gridColumns: 'composer-grid-columns',
  dropdownKb: 'composer-dropdown-kb',
} as const;

export const COMPOSER_API_KEYS = {
  contentList: '/api/content?page=1&page_size=50',
  contentRewrite: '/api/content/rewrite',
  contentGenerate: '/api/content/generate',
  promptRefine: '/api/prompts/refine',
  kbChat: '/api/kb/chat',
  knowledgeBasesCreate: '/api/knowledge-bases',
  jobsCreate: '/api/jobs',
  fileUploadAudio: '/api/files/upload/audio',
  fileUploadDocument: '/api/files/upload/document',
  knowledgeBasesList: '/knowledge-bases?page=1&page_size=100',
  allVideosList: '/videos?page=1&page_size=100',
  playlistQueueStatus: '/yt-playlists/queue-status',
  playlistBatchQueue: '/api/yt-playlists/batch-queue',
  llmContentGeneration: '/llm/content-generation',
  llmWritingAssist: '/llm/writing-assist',
  systemReloadBlacklist: '/api/system/reload-blacklist',
} as const;

export const COMPOSER_TOOL_URLS = {
  teleprompter: process.env.NEXT_PUBLIC_TELEPROMPTER_URL || 'http://127.0.0.1:3450',
} as const;

export const composerKbVideosKey = (kbId: string) =>
  `/knowledge-bases/${kbId}/videos?page=1&page_size=100`;

export const composerKbVideosRefreshKey = (kbId: string | null) =>
  `/knowledge-bases/${kbId}/videos`;

export const composerKbGeneratedContentKey = (kbId: string) =>
  `/knowledge-bases/${kbId}/generated-content?page=1&page_size=100`;

export const composerYtChannelsKey = (kbId: string) =>
  `/yt-playlists/channels?kb_id=${kbId}`;

export const composerContentRoute = (contentId: string) =>
  `/api/content/${contentId}`;

export const composerContentTitleRoute = (contentId: string) =>
  `/api/content/${contentId}/title`;

export const composerContentAddToKbRoute = (contentId: string) =>
  `/api/content/${contentId}/add-to-kb`;

export const composerVideoRoute = (videoId: string, apiBaseUrl = '/api') =>
  `${apiBaseUrl}/videos/${videoId}`;

export const composerVideoTranscriptRoute = (videoId: string, apiBaseUrl = '/api') =>
  `${apiBaseUrl}/videos/${videoId}/transcript`;

export const composerVideoTranscriptJsonKey = (videoId: string) =>
  `/videos/${videoId}/transcript?format=json`;

export const composerJobRoute = (jobId: string) =>
  `/api/jobs/${jobId}`;

export const composerTeleprompterScriptUrl = (encodedScript: string) =>
  `${COMPOSER_TOOL_URLS.teleprompter}#script=${encodedScript}`;