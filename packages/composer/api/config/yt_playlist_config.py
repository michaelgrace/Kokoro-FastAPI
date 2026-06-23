"""Configuration loader for YouTube playlist settings."""
import json
import os
from typing import Dict, Any
from pathlib import Path


class YtPlaylistConfig:
    """Load and access YouTube playlist settings from JSON config file."""
    
    _instance = None
    _config: Dict[str, Any] = {}
    
    def __new__(cls):
        """Singleton pattern - only one config instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance
    
    def _load_config(self):
        """Load configuration from JSON file."""
        config_path = Path(__file__).parent.parent / "config" / "yt_playlist_settings.json"
        
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            self._config = json.load(f)
    
    def reload(self):
        """Reload configuration from file (for hot-reload without restart)."""
        self._load_config()
    
    # Rate Limiting
    @property
    def transcript_check_delay(self) -> float:
        """Seconds between transcript availability checks."""
        return float(self._config["rate_limiting"]["transcript_check_delay_seconds"])
    
    @property
    def download_delay(self) -> int:
        """Seconds between actual downloads."""
        return int(self._config["rate_limiting"]["download_delay_seconds"])
    
    @property
    def max_concurrent_checks(self) -> int:
        """Max concurrent transcript checks."""
        return int(self._config["rate_limiting"]["max_concurrent_checks"])
    
    # Quota
    @property
    def daily_enumeration_limit(self) -> int:
        """Max channel update queries per day."""
        return int(self._config["quota"]["daily_enumeration_limit"])
    
    @property
    def daily_download_limit(self) -> int:
        """Max videos processed per day."""
        return int(self._config["quota"]["daily_download_limit"])
    
    @property
    def max_queue_size(self) -> int:
        """Max videos that can be queued at once."""
        return int(self._config["quota"]["max_queue_size"])
    
    @property
    def update_channel_cooldown_days(self) -> int:
        """Days between channel updates."""
        return int(self._config["quota"]["update_channel_cooldown_days"])
    
    @property
    def queue_process_interval_hours(self) -> int:
        """Hours between queue processing."""
        return int(self._config["quota"]["queue_process_interval_hours"])
    
    @property
    def spread_hours(self) -> int:
        """Hours to spread daily downloads over."""
        return int(self._config["quota"]["spread_hours"])
    
    @property
    def default_enumeration_limit(self) -> int:
        """Videos fetched per channel update."""
        return int(self._config["quota"]["default_enumeration_limit"])
    
    # Auto Refresh
    @property
    def auto_refresh_enabled(self) -> bool:
        """Auto-check sources for new uploads."""
        return bool(self._config["auto_refresh"]["enabled"])
    
    @property
    def default_refresh_interval_hours(self) -> int:
        """How often to check for new uploads (hours)."""
        return int(self._config["auto_refresh"]["default_interval_hours"])
    
    @property
    def check_on_startup(self) -> bool:
        """Run refresh check when API starts."""
        return bool(self._config["auto_refresh"]["check_on_startup"])
    
    # UI
    @property
    def default_filter(self) -> str:
        """Initial filter when opening KB."""
        return str(self._config["ui"]["default_filter"])
    
    @property
    def show_rejected_by_default(self) -> bool:
        """Show rejected videos without enabling filter."""
        return bool(self._config["ui"]["show_rejected_by_default"])
    
    @property
    def sort_priority(self) -> list:
        """Order videos by transcript availability."""
        return list(self._config["ui"]["sort_priority"])
    
    @property
    def items_per_page(self) -> int:
        """Items per page in UI."""
        return int(self._config["ui"]["items_per_page"])
    
    # Processing
    @property
    def retry_failed_downloads(self) -> bool:
        """Automatically retry failed downloads."""
        return bool(self._config["processing"]["retry_failed_downloads"])
    
    @property
    def max_retries(self) -> int:
        """Max retry attempts."""
        return int(self._config["processing"]["max_retries"])
    
    @property
    def retry_delay_minutes(self) -> int:
        """Wait time between retries."""
        return int(self._config["processing"]["retry_delay_minutes"])
    
    # Notifications
    @property
    def notify_on_new_uploads(self) -> bool:
        """Notify users when new uploads detected."""
        return bool(self._config["notifications"]["notify_on_new_uploads"])
    
    @property
    def notify_on_queue_complete(self) -> bool:
        """Notify when all queued videos processed."""
        return bool(self._config["notifications"]["notify_on_queue_complete"])
    
    @property
    def notify_on_daily_quota_reached(self) -> bool:
        """Notify when daily quota limit reached."""
        return bool(self._config["notifications"]["notify_on_daily_quota_reached"])


# Global config instance
config = YtPlaylistConfig()


# Example usage:
if __name__ == "__main__":
    print(f"Transcript check delay: {config.transcript_check_delay}s")
    print(f"Daily download limit: {config.daily_download_limit}")
    print(f"Max queue size: {config.max_queue_size}")
    print(f"Auto-refresh enabled: {config.auto_refresh_enabled}")
    print(f"Default filter: {config.default_filter}")
