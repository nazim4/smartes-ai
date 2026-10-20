"""
Application settings.

Loads from environment variables, with a fallback to a local .env file.
Copy .env.example to .env and fill in the values before running.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# --- path helpers ------------------------------------------------------------

AI_ROOT = Path(__file__).resolve().parent.parent          # apps/ai/
REPO_ROOT = AI_ROOT.parent.parent                          # repo root


def _default_contracts_dir() -> Path:
    """Look for packages/contracts/dist relative to the repo root."""
    return REPO_ROOT / "packages" / "contracts" / "dist"


# --- settings ----------------------------------------------------------------

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(AI_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )

    # --- identity ------------------------------------------------------------
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # --- estate app ----------------------------------------------------------
    estate_app_url: str = Field(
        default="http://localhost:3000", alias="ESTATE_APP_URL"
    )
    ai_key: str = Field(default="dev-key", alias="AI_KEY")
    hmac_secret: str = Field(default="dev-secret", alias="HMAC_SECRET")

    # --- Anthropic -----------------------------------------------------------
    anthropic_api_key: Optional[str] = Field(
        default=None, alias="ANTHROPIC_API_KEY"
    )

    # --- Cloudflare R2 -------------------------------------------------------
    r2_account_id: Optional[str] = Field(default=None, alias="R2_ACCOUNT_ID")
    r2_access_key: Optional[str] = Field(default=None, alias="R2_ACCESS_KEY")
    r2_secret_key: Optional[str] = Field(default=None, alias="R2_SECRET_KEY")
    r2_bucket: str = Field(default="smartes-ai", alias="R2_BUCKET")
    r2_public_base: str = Field(default="", alias="R2_PUBLIC_BASE")

    # --- storage -------------------------------------------------------------
    storage_driver: str = Field(default="local", alias="STORAGE_DRIVER")
    storage_local_dir: str = Field(default="", alias="STORAGE_LOCAL_DIR")
    storage_public_base: str = Field(
        default="http://localhost:8000/files", alias="STORAGE_PUBLIC_BASE"
    )

    # --- AI runtime ----------------------------------------------------------
    config_poll_seconds: int = Field(default=60, alias="CONFIG_POLL_SECONDS")
    frame_rate: int = Field(default=5, alias="FRAME_RATE")

    # --- contracts -----------------------------------------------------------
    contracts_dir: Optional[str] = Field(default=None, alias="CONTRACTS_DIR")

    # --- derived -------------------------------------------------------------
    @property
    def contracts_path(self) -> Path:
        if self.contracts_dir:
            return Path(self.contracts_dir)
        return _default_contracts_dir()

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in ("production", "prod")
    @property
    def storage_path(self) -> Path:
        """Filesystem path for the local-disk storage driver."""
        if self.storage_local_dir:
            return Path(self.storage_local_dir)
        return AI_ROOT / "data" / "alerts"

    # --- validation ----------------------------------------------------------
    @field_validator("frame_rate")
    @classmethod
    def _frame_rate_reasonable(cls, v: int) -> int:
        if not 1 <= v <= 30:
            raise ValueError("frame_rate must be between 1 and 30")
        return v

    @field_validator("config_poll_seconds")
    @classmethod
    def _poll_reasonable(cls, v: int) -> int:
        if not 10 <= v <= 600:
            raise ValueError("config_poll_seconds must be between 10 and 600")
        return v


# --- singleton ---------------------------------------------------------------

settings = Settings()