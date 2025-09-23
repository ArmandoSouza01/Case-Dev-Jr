"""
Application configuration settings - SIMPLIFIED VERSION
"""
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Simplified application settings loaded from environment variables.
    """

    # Environment
    ENVIRONMENT: str = Field(default="development", description="Environment name")
    DEBUG: bool = Field(default=False, description="Debug mode")

    # Database
    POSTGRES_DB: str = Field(default="trading_backtest", description="PostgreSQL database name")
    POSTGRES_USER: str = Field(default="postgres", description="PostgreSQL username")
    POSTGRES_PASSWORD: str = Field(default="postgres123", description="PostgreSQL password")
    POSTGRES_HOST: str = Field(default="localhost", description="PostgreSQL host")
    POSTGRES_PORT: int = Field(default=5432, description="PostgreSQL port")
    DATABASE_URL: Optional[str] = Field(default=None, description="Complete database URL")

    # API Configuration
    API_HOST: str = Field(default="0.0.0.0", description="API host")
    API_PORT: int = Field(default=8000, description="API port")
    API_RELOAD: bool = Field(default=True, description="API auto-reload")

    # Security
    SECRET_KEY: str = Field(default="your-super-secret-key-change-this", description="Secret key")

    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FILE_PATH: str = Field(default="logs/app.log", description="Log file path")
    LOG_FORMAT: str = Field(default="text", description="Log format (text or json)")
    LOG_MAX_SIZE: str = Field(default="10MB", description="Max log file size")
    LOG_BACKUP_COUNT: int = Field(default=5, description="Number of backup log files")

    # Backtest Configuration
    DEFAULT_CASH: float = Field(default=100000.0, description="Default cash for backtests")
    DEFAULT_COMMISSION: float = Field(default=0.001, description="Default commission rate")

    # Metrics
    ENABLE_METRICS: bool = Field(default=False, description="Enable Prometheus metrics")
    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "extra": "ignore"  # Ignore extra environment variables
    }


# Create global settings instance
settings = Settings()
