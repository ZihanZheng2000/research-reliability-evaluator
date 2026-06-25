from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_model: str
    use_llm: bool


def load_settings(use_llm_override: bool | None = None) -> Settings:
    load_dotenv()
    use_llm_env = os.getenv("USE_LLM", "true").strip().lower() in {"1", "true", "yes", "on"}
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        use_llm=use_llm_env if use_llm_override is None else use_llm_override,
    )
