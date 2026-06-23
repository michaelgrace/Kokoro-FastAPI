/**
 * StatusBadge Component
 * 
 * Displays YouTube video status in the curation workflow.
 * Only shown for YouTube videos with YT playlist tracking.
 * 
 * States:
 * - in_kb: Green - Video downloaded and in knowledge base
 * - queued: Yellow - Waiting in download queue (shows position)
 * - failed: Red - Download failed (shows error tooltip + retry button)
 * - rejected: Gray - User rejected (can re-enable)
 * - discovered: Light gray - Found but not downloaded yet
 */


export type YTStatus = 'in_kb' | 'queued' | 'failed' | 'rejected' | 'discovered';

interface StatusBadgeProps {
  status: YTStatus;
  queuePosition?: number | null;
  failedReason?: string | null;
  onRetry?: () => void;
  onReEnable?: () => void;
  compact?: boolean; // For list view (smaller)
}

export default function StatusBadge({
  status,
  queuePosition,
  failedReason,
  onRetry,
  onReEnable,
  compact = false
}: StatusBadgeProps) {
  // Don't render if no status
  if (!status) return null;

  const sizeClasses = compact ? 'text-11 px-1.5 py-0.5' : 'text-11 px-2 py-1';
  
  const configs = {
    in_kb: {
      label: 'in KB',
      bgColor: 'bg-green-500/20',
      textColor: 'text-green-400',
      borderColor: 'border-green-500/40',
      icon: '✓',
      tooltip: 'Video downloaded and in knowledge base'
    },
    queued: {
      label: queuePosition ? `Queued #${queuePosition}` : 'Queued',
      bgColor: 'bg-yellow-500/20',
      textColor: 'text-yellow-400',
      borderColor: 'border-yellow-500/40',
      icon: '⏳',
      tooltip: `Waiting in download queue${queuePosition ? ` (position ${queuePosition})` : ''}`
    },
    failed: {
      label: 'Failed',
      bgColor: 'bg-red-500/20',
      textColor: 'text-red-400',
      borderColor: 'border-red-500/40',
      icon: '✕',
      tooltip: failedReason || 'Download failed - click to retry'
    },
    rejected: {
      label: 'Rejected',
      bgColor: 'bg-gray-500/20',
      textColor: 'text-gray-400',
      borderColor: 'border-gray-500/40',
      icon: '⊘',
      tooltip: 'Rejected by user - click to re-enable'
    },
    discovered: {
      label: 'Not Downloaded',
      bgColor: 'bg-gray-600/20',
      textColor: 'text-gray-500',
      borderColor: 'border-gray-600/40',
      icon: '○',
      tooltip: 'Video discovered but not downloaded yet'
    }
  };

  const config = configs[status];
  if (!config) return null;

  const badge = (
    <div 
      className={`
        inline-flex items-center gap-1 rounded-full border
        ${config.bgColor} ${config.textColor} ${config.borderColor}
        ${sizeClasses} font-semibold
        ${(status === 'failed' && onRetry) || (status === 'rejected' && onReEnable) ? 'cursor-pointer hover:brightness-110' : ''}
        transition-all
      `}
      title={config.tooltip}
      onClick={() => {
        if (status === 'failed' && onRetry) onRetry();
        if (status === 'rejected' && onReEnable) onReEnable();
      }}
    >
      <span className="leading-none">{config.icon}</span>
      <span className="leading-none">{config.label}</span>
    </div>
  );

  return badge;
}
