from __future__ import annotations

import json
import re
import time
from typing import Any

from .config import load_settings


def strip_code_fences(text: str) -> str:
    text = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL)
    return match.group(1).strip() if match else text


def parse_json_safely(text: str) -> Any:
    cleaned = strip_code_fences(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            return json.loads(cleaned[start : end + 1])
        start = cleaned.find("[")
        end = cleaned.rfind("]")
        if start >= 0 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


def call_llm(prompt: str, *, use_llm: bool | None = None, max_retries: int = 2) -> str | None:
    settings = load_settings(use_llm)
    if not settings.use_llm or not settings.openai_api_key:
        return None
    try:
        from openai import OpenAI
    except Exception:
        return None
    client = OpenAI(api_key=settings.openai_api_key)
    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
            )
            return response.choices[0].message.content or ""
        except Exception:
            if attempt == max_retries:
                return None
            time.sleep(0.5 * (attempt + 1))
    return None


def call_llm_json(prompt: str, *, use_llm: bool | None = None) -> Any | None:
    text = call_llm(prompt, use_llm=use_llm)
    if not text:
        return None
    try:
        return parse_json_safely(text)
    except Exception:
        return None
