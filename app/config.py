"""
Configuration module - loads settings from environment variables.
Follows 12-factor app principles.
"""
import os
from functools import lru_cache


class Settings:
    """Application settings loaded from environment variables."""
    
    def __init__(self):
        self.database_url: str = os.getenv("DATABASE_URL", "sqlite:////data/app.db")
        self.webhook_secret: str | None = os.getenv("WEBHOOK_SECRET")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    
    @property
    def db_path(self) -> str:
        """Extract the file path from the DATABASE_URL."""
        url = self.database_url
        if url.startswith("sqlite:///"):
            return url[len("sqlite:///"):]
        return url
    
    def is_configured(self) -> bool:
        """Check if all required configuration is present."""
        return self.webhook_secret is not None and len(self.webhook_secret) > 0


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
