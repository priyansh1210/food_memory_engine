"""Thin Gemini wrapper with safe-defaults + retry."""
import time
from typing import Any

import google.generativeai as genai

from common.config import GEMINI_MODEL, GOOGLE_API_KEY

_configured = False


def _ensure_configured() -> None:
    global _configured
    if _configured:
        return
    if not GOOGLE_API_KEY:
        raise RuntimeError(
            "GOOGLE_API_KEY not set. Get a free key at https://aistudio.google.com/apikey"
        )
    genai.configure(api_key=GOOGLE_API_KEY)
    _configured = True


def generate(
    prompt: str,
    system: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 2048,
    retries: int = 2,
) -> str:
    _ensure_configured()
    model = genai.GenerativeModel(
        GEMINI_MODEL,
        system_instruction=system,
        generation_config={
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        },
    )
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = model.generate_content(prompt)
            return (resp.text or "").strip()
        except Exception as e:  # noqa: BLE001
            last_err = e
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Gemini generate failed: {last_err}")


def generate_json(prompt: str, system: str | None = None, **kwargs: Any) -> str:
    """Variant that asks for JSON-only output. Caller is responsible for parsing."""
    sys_inst = (system or "") + "\nRespond with valid JSON only. No prose, no code fences."
    return generate(prompt, system=sys_inst, **kwargs)
