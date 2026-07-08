"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "csv"
LOGS_DIR = PROJECT_ROOT / "logs"


@dataclass(frozen=True)
class Settings:
    llm_provider: str
    llm_model: str
    llm_temperature: float
    llm_timeout_seconds: int
    llm_max_retries: int
    openai_api_key: str | None
    anthropic_api_key: str | None
    gemini_api_key: str | None
    grok_api_key: str | None
    ollama_base_url: str
    data_dir: Path
    logs_dir: Path
    mock_llm: bool = False


def get_settings(mock_llm: bool = False) -> Settings:
    return Settings(
        llm_provider=os.getenv("LLM_PROVIDER", "openai").lower(),
        llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        llm_temperature=float(os.getenv("LLM_TEMPERATURE", "0.2")),
        llm_timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "30")),
        llm_max_retries=int(os.getenv("LLM_MAX_RETRIES", "3")),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        grok_api_key=os.getenv("GROK_API_KEY"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        data_dir=DATA_DIR,
        logs_dir=LOGS_DIR,
        mock_llm=mock_llm,
    )
