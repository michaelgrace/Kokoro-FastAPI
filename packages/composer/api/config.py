from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
import os

class Settings(BaseSettings):
    # Core
    app_name: str = "yt-sub-ingest-api"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    database_url: str = Field(..., alias="DATABASE_URL")

    # Ingestion
    max_playlist_items: int = Field(200, alias="MAX_PLAYLIST_ITEMS")
    default_max_items: int = Field(3, alias="DEFAULT_MAX_ITEMS")  # Default limit for playlists/channels if not specified
    max_items_limit: int = Field(10, alias="MAX_ITEMS_LIMIT")  # Hard limit per query
    ingest_delay_seconds: float = Field(1.5, alias="INGEST_DELAY_SECONDS")
    
    # Smart Enumeration
    enumeration_multiplier: int = Field(5, alias="ENUMERATION_MULTIPLIER")
    max_enumeration_absolute: int = Field(100, alias="MAX_ENUMERATION_ABSOLUTE")
    
    # Rate Limiting - Per User
    user_max_queries_per_hour: int = Field(5, alias="USER_MAX_QUERIES_PER_HOUR")
    user_max_downloads_per_hour: int = Field(20, alias="USER_MAX_DOWNLOADS_PER_HOUR")
    user_max_downloads_per_day: int = Field(50, alias="USER_MAX_DOWNLOADS_PER_DAY")
    
    # Rate Limiting - Per URL
    url_max_queries_per_hour: int = Field(3, alias="URL_MAX_QUERIES_PER_HOUR")
    url_max_queries_per_day: int = Field(10, alias="URL_MAX_QUERIES_PER_DAY")
    
    # Rate Limiting - Global
    global_max_enumerations_per_hour: int = Field(200, alias="GLOBAL_MAX_ENUMERATIONS_PER_HOUR")
    global_max_downloads_per_hour: int = Field(40, alias="GLOBAL_MAX_DOWNLOADS_PER_HOUR")
    global_max_transcripts_per_hour: int = Field(100, alias="GLOBAL_MAX_TRANSCRIPTS_PER_HOUR")
    
    # Admin Settings
    admin_bypass_rate_limits: bool = Field(True, alias="ADMIN_BYPASS_RATE_LIMITS")
    # Keep raw string then parse manually to avoid pydantic json parsing issues when value is simple
    allowed_langs_raw: str = Field("en", alias="ALLOWED_LANGS")
    prefer_auto_subs: bool = Field(False, alias="PREFER_AUTO_SUBS")
    enrichment_default: bool = Field(True, alias="DEFAULT_ENRICHMENT")
    store_raw_subs: bool = Field(True, alias="STORE_RAW_SUBS")
    raw_subs_root: str = Field("captions", alias="RAW_SUBS_ROOT")  # Stores plain text transcripts (JSON3 extracted)
    noise_tokens_raw: str = Field("[Music],[Applause],[Laughter]", alias="NOISE_TOKENS")
    api_base: str | None = Field(None, alias="API_BASE")

    # Future integrations (stubs)
    ragflow_api_url: str | None = Field(None, alias="RAGFLOW_API_URL")
    ragflow_api_key: str | None = Field(None, alias="RAGFLOW_API_KEY")
    ragflow_enabled: bool = Field(False, alias="RAGFLOW_ENABLED")
    tavily_api_key: str | None = Field(None, alias="TAVILY_API_KEY")  # For RAGFlow chat web search
    youtube_api_key: str | None = Field(None, alias="YOUTUBE_API_KEY")
    openai_api_key: str | None = Field(None, alias="OPENAI_API_KEY")
    openai_ai_model: str = Field("gpt-4o-mini", alias="OPENAI_AI_MODEL")  # Default AI model for generation
    gemini_api_key: str | None = Field(None, alias="GEMINI_API_KEY")
    # Local Whisper API endpoint used by the transcribe PoC (optional)
    local_whisper_api: str | None = Field(None, alias="LOCAL_WHISPER_API")
    # Docling API for text enhancement
    docling_api_url: str | None = Field(None, alias="DOCLING_API_URL")

    @property
    def allowed_langs(self) -> List[str]:
        raw = self.allowed_langs_raw.strip()
        if not raw:
            return ["en"]
        if raw.startswith('[') and raw.endswith(']') and ',' not in raw and '"' not in raw and "'" not in raw:
            # Edge case: user put [en]; strip brackets
            inner = raw[1:-1].strip()
            if inner:
                return [inner]
        if raw.startswith('['):
            # attempt simple JSON list parse
            try:
                import json
                data = json.loads(raw)
                if isinstance(data, list):
                    return [str(x).strip() for x in data if str(x).strip()]
            except Exception:
                pass
        # fallback comma separated
        return [s.strip() for s in raw.split(',') if s.strip()]

    @property
    def noise_tokens(self) -> List[str]:
        raw = self.noise_tokens_raw.strip()
        if not raw:
            return []
        if raw.startswith('[') and raw.endswith(']'):
            # remove brackets if simple bracket style without quotes
            inner = raw[1:-1]
            if '[' not in inner and ']' not in inner and '"' not in inner and "'" not in inner:
                raw = inner
        # Accept JSON list form
        if raw.startswith('['):
            try:
                import json
                data = json.loads(raw)
                if isinstance(data, list):
                    return [str(x).strip() for x in data if str(x).strip()]
            except Exception:
                pass
        return [s.strip() for s in raw.split(',') if s.strip()]

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra environment variables

settings = Settings()  # type: ignore


# ============================================================================
# YOUTUBE PLAYLIST CONFIG
# ============================================================================

import json
from pathlib import Path

class YtPlaylistConfig:
    """Load and access YouTube playlist settings from JSON config file."""
    
    _instance = None
    _config: dict = {}
    
    def __new__(cls):
        """Singleton pattern - only one config instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance
    
    def _load_config(self):
        """Load configuration from JSON file."""
        # Config file is in /app/config/yt_playlist_settings.json in Docker
        # or packages/downloader/config/yt_playlist_settings.json locally
        config_path = Path("/app/config/yt_playlist_settings.json")
        if not config_path.exists():
            # Fallback for local development
            config_path = Path(__file__).parent.parent / "config" / "yt_playlist_settings.json"
        
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            self._config = json.load(f)
    
    def reload(self):
        """Reload configuration from file (for hot-reload without restart)."""
        self._load_config()
    
    # Quota
    @property
    def daily_enumeration_limit(self) -> int:
        return int(self._config["quota"]["daily_enumeration_limit"])
    
    @property
    def daily_download_limit(self) -> int:
        return int(self._config["quota"]["daily_download_limit"])
    
    @property
    def max_queue_size(self) -> int:
        return int(self._config["quota"]["max_queue_size"])
    
    @property
    def update_channel_cooldown_days(self) -> int:
        return int(self._config["quota"]["update_channel_cooldown_days"])
    
    @property
    def queue_process_interval_hours(self) -> int:
        return int(self._config["quota"]["queue_process_interval_hours"])
    
    @property
    def default_enumeration_limit(self) -> int:
        return int(self._config["quota"]["default_enumeration_limit"])


yt_playlist_config = YtPlaylistConfig()
