import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None if os.getenv("PRODUCTOS_TEST") else ROOT / ".env", env_ignore_empty=True, extra="ignore")

    llm_mode: Literal["auto", "demo", "live", "plan"] = "auto"
    claude_bin: str | None = None
    claude_plan_model: str | None = None
    anthropic_api_key: SecretStr | None = None
    anthropic_base_url: str | None = None
    anthropic_model: str = "claude-opus-5-6"
    anthropic_effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"
    daily_cost_limit_usd: float = 5.0
    database_url: str = "postgresql+psycopg://productos:productos@localhost:5432/productos"
    github_token: SecretStr | None = None
    products_dir: Path = ROOT / "products"
    metabase_url: str | None = None
    metabase_key_file: Path | None = None
    max_upload_mb: int = 8
    allowed_hosts: str = "localhost,127.0.0.1,backend,testserver"

    @property
    def mode(self) -> Literal["demo", "live"]:
        """`live` without a key lets the SDK use an `ant auth login` profile."""
        if self.llm_mode == "auto":
            return "live" if self.anthropic_api_key else "demo"
        return "demo" if self.llm_mode == "demo" else "live"

    @property
    def on_plan(self) -> bool:
        """Use the Claude Code app and its Claude plan sign-in instead of the API."""
        return self.llm_mode == "plan"

    @property
    def model_name(self) -> str:
        return (self.claude_plan_model or "your Claude plan") if self.on_plan else self.anthropic_model

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        return "postgresql+psycopg://" + url.split("://", 1)[1] if url.startswith(("postgresql://", "postgres://")) else url


@lru_cache
def get_settings() -> Settings:
    return Settings()
