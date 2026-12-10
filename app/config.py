from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: str = "development"
    # Harus sama dengan AI_SERVICE_API_KEY di backend Go (header X-Internal-Service-Key).
    internal_service_key: str = ""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_fallback_model: str = "gemini-flash-lite-latest"  # dipakai saat percobaan ulang; kosongkan untuk mematikan
    gemini_embedding_model: str = "gemini-embedding-001"
    # Per percobaan; 2 percobaan (7s + 7s) + fallback tetap < AI_SERVICE_TIMEOUT backend (30s).
    # Latensi tier gratis biasanya 1-2s tapi kadang melonjak ~13s; percobaan ulang umumnya cepat.
    llm_timeout_seconds: float = 7.0

    intent_model_path: Path = ROOT / "models" / "intent_clf.joblib"
    intent_min_confidence: float = 0.45
    catalog_path: Path = ROOT / "data" / "catalog.json"
    knowledge_dir: Path = ROOT / "knowledge"
    chroma_dir: Path = ROOT / ".chroma"
    rag_top_k: int = 4

    @property
    def llm_enabled(self) -> bool:
        return bool(self.gemini_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
