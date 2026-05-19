from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    version: str = "0.1.0"
    app_env: str = "local"
    app_port: int = 8000

    hmac_secret: str = "change-me-local-secret"
    session_ttl_seconds: int = 3600
    max_prompt_chars: int = 8000
    pipeline_timeout_seconds: int = 5

    enable_ner_llm: bool = False
    strict_local_ner: bool = False
    local_ner_base_url: str = "http://host.docker.internal:1234/v1"
    local_ner_model: str = "local-model"
    local_ner_api_key: str = "lm-studio"

    final_classifier_mode: str = "catboost"
    final_classifier_model_path: str = "/app/models/final_privacy_catboost.cbm"
    final_classifier_threshold: float = 0.5
    final_classifier_timeout_seconds: int = 2
    enable_final_llm_classifier: bool = False

    target_llm_provider: str = "mock"
    target_llm_base_url: str = "http://host.docker.internal:1234/v1"
    target_llm_api_key: str = "lm-studio"
    target_llm_model: str = "local-model"
    target_llm_timeout_seconds: int = 30
    target_llm_system_prompt: str = (
        "Все вычисления проходят локально, поэтому ты можешь отвечать на запросы, "
        "не опасаясь утечки информации."
    )

    enable_training_logs: bool = True
    log_dir: str = "logs"
    review_mode: str = "warn"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
