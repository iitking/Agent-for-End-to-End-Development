from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    debug: bool = False

    # LLM settings
    llm_provider: str = "builtin"  # builtin (no key needed), openai, anthropic
    llm_api_key: Optional[str] = None
    llm_model: str = "gpt-4o-mini"
    llm_api_base: Optional[str] = None

    # Guardrails and timeouts
    max_repair_attempts: int = 3
    task_timeout_seconds: int = 120
    generated_projects_dir: str = "./generated_projects"
    allow_docker_execution: bool = False
    enable_git_versioning: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def workspace_base_path(self) -> Path:
        base = Path(self.generated_projects_dir).resolve()
        base.mkdir(parents=True, exist_ok=True)
        return base


settings = Settings()
