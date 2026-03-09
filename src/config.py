from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(slots=True)
class Settings:
    project_root: Path
    database_path: Path
    prompt_path: Path
    log_level: str
    request_timeout: int
    max_readme_chars: int
    max_readme_excerpt_chars: int
    telegram_bot_token: str | None
    telegram_chat_id: str | None
    llm_api_key: str | None
    llm_base_url: str
    llm_model: str
    llm_timeout: int
    github_token: str | None


def load_settings() -> Settings:
    load_dotenv()

    project_root = Path(__file__).resolve().parent.parent

    return Settings(
        project_root=project_root,
        database_path=project_root / os.getenv("DATABASE_PATH", "data/radar.db"),
        prompt_path=project_root / "src/prompts/opportunity_analysis.txt",
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        request_timeout=int(os.getenv("REQUEST_TIMEOUT", "20")),
        max_readme_chars=int(os.getenv("MAX_README_CHARS", "12000")),
        max_readme_excerpt_chars=int(os.getenv("MAX_README_EXCERPT_CHARS", "3500")),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN"),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID"),
        llm_api_key=os.getenv("LLM_API_KEY"),
        llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        llm_timeout=int(os.getenv("LLM_TIMEOUT", "60")),
        github_token=os.getenv("GITHUB_TOKEN"),
    )
