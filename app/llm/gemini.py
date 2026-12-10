"""Client Gemini dengan timeout, retry 1x, dan klasifikasi error (kuota / timeout / lainnya).

Semua pemanggil WAJIB menangani LLMError dan menyediakan fallback, sehingga layanan tetap menjawab
saat API lambat atau kuota tier gratis habis.
"""
from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from functools import lru_cache

from app.config import get_settings

log = logging.getLogger("ai.gemini")
_pool = ThreadPoolExecutor(max_workers=4)


class LLMError(Exception):
    """code: LLM_DISABLED | LLM_QUOTA_EXCEEDED | LLM_TIMEOUT | LLM_BAD_OUTPUT | LLM_ERROR"""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


@lru_cache
def _client():
    from google import genai

    s = get_settings()
    if not s.gemini_api_key:
        raise LLMError("LLM_DISABLED", "GEMINI_API_KEY belum diisi")
    return genai.Client(api_key=s.gemini_api_key)


def _classify(exc: Exception) -> LLMError:
    if isinstance(exc, LLMError):
        return exc
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    text = str(exc).lower()
    if code == 429 or "resource_exhausted" in text or "quota" in text:
        return LLMError("LLM_QUOTA_EXCEEDED", str(exc)[:200])
    if isinstance(exc, (FutureTimeout, TimeoutError)) or "timeout" in text or "deadline" in text:
        return LLMError("LLM_TIMEOUT", str(exc)[:200])
    return LLMError("LLM_ERROR", str(exc)[:200])


def _call_with_retry(fn, retries: int = 1):
    """fn(model) -> hasil. Percobaan ulang memakai model cadangan (jika diset), karena error tier gratis
    paling sering 503 'high demand' / latensi melonjak pada satu model tertentu."""
    s = get_settings()
    models = [s.gemini_model] + ([s.gemini_fallback_model] if s.gemini_fallback_model else [])
    last: LLMError | None = None
    for attempt in range(retries + 1):
        model = models[min(attempt, len(models) - 1)]
        try:
            return _pool.submit(fn, model).result(timeout=s.llm_timeout_seconds)
        except Exception as exc:  # noqa: BLE001 - diklasifikasikan di bawah
            last = _classify(exc)
            log.warning("gemini attempt %s (%s) gagal: %s %s", attempt + 1, model, last.code, last.detail[:160])
            if last.code == "LLM_DISABLED":
                break
            # Kuota tier gratis dihitung per model: 429 hanya layak dicoba lagi bila ada model cadangan.
            if last.code == "LLM_QUOTA_EXCEEDED" and len(models) < 2:
                break
            if last.code != "LLM_QUOTA_EXCEEDED":
                time.sleep(0.6)
    raise last  # type: ignore[misc]


def generate_text(prompt: str, system: str, temperature: float = 0.3) -> str:
    from google.genai import types

    s = get_settings()
    client = _client()

    def run(model):
        resp = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=system, temperature=temperature,
                                               max_output_tokens=600),
        )
        return (resp.text or "").strip()

    text = _call_with_retry(run)
    if not text:
        raise LLMError("LLM_BAD_OUTPUT", "jawaban kosong")
    return text


def generate_json(prompt: str, system: str, schema: dict) -> dict:
    """Minta output JSON terstruktur (response_schema) lalu parse."""
    from google.genai import types

    s = get_settings()
    client = _client()

    def run(model):
        resp = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=system, temperature=0,
                                               response_mime_type="application/json",
                                               response_schema=schema, max_output_tokens=800),
        )
        return resp.text or ""

    raw = _call_with_retry(run)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LLMError("LLM_BAD_OUTPUT", f"JSON tidak valid: {raw[:120]}") from exc


def embed(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    from google.genai import types

    s = get_settings()
    client = _client()

    def run(_model):
        resp = client.models.embed_content(model=s.gemini_embedding_model, contents=texts,
                                           config=types.EmbedContentConfig(task_type=task_type))
        return [e.values for e in resp.embeddings]

    return _call_with_retry(run)
