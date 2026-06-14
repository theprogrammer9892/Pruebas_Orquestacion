from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "video-search-rag"
    APP_ENV: str = "dev"
    APP_VERSION: str = "0.1.0"
    # ─────────────────────────────
    # APP
    # ─────────────────────────────
    app_name: str = "video-search-rag"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    # ─────────────────────────────
    # POSTGRESQL
    # ─────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "video_search"
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_schema: str = "public"

    database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/video_search"
    )

    # ─────────────────────────────
    # POSTGREST
    # ─────────────────────────────
    postgrest_url: str = "http://localhost:3000"
    postgrest_schema: str = "public"

    # ─────────────────────────────
    # QDRANT
    # ─────────────────────────────
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION: str = "video_search_hybrid"
    QDRANT_VECTOR_SIZE: int = 4096
    QDRANT_DISTANCE: str = "COSINE"

    # ─────────────────────────────
    # EMBEDDINGS
    # ─────────────────────────────
    embedding_provider: str = "openrouter"
    embedding_model: str = "qwen/qwen3-embedding-8b"
    embedding_batch_size: int = 16
    embedding_timeout_seconds: int = 120

    openrouter_api_key: Optional[str] = None
    openrouter_embedding_url: str = "https://openrouter.ai/api/v1/embeddings"

    # ─────────────────────────────
    # RERANKER
    # ─────────────────────────────
    reranker_enabled: bool = False
    reranker_provider: str = "noop"
    reranker_model: Optional[str] = None
    reranker_top_k: int = 50

    # ─────────────────────────────
    # SEARCH
    # ─────────────────────────────
    default_top_k: int = 10
    lexical_top_k: int = 50
    vector_top_k: int = 50
    entity_top_k: int = 30
    visual_top_k: int = 50
    rrf_k: int = 60

    # ─────────────────────────────
    # DATA PATHS
    # ─────────────────────────────
    textual_json_dir: str = "data/raw/textual_json"
    visual_json_dir: str = "data/raw/visual_json"
    processed_dir: str = "data/processed"
    exports_dir: str = "data/exports"

    # ─────────────────────────────
    # SECURITY
    # ─────────────────────────────
    enable_auth: bool = False
    api_key: Optional[str] = None

     # ─────────────────────────────
    # LEXICAL / TRIGRAM SEARCH
    # ─────────────────────────────
    MIN_QUERY_TOKEN_LENGTH: int = 3

    TEXT_TRIGRAM_SHORT_QUERY_MAX_LENGTH: int = 8
    TEXT_TRIGRAM_MEDIUM_QUERY_MAX_LENGTH: int = 15
    TEXT_TRIGRAM_SHORT_QUERY_THRESHOLD: float = 0.55
    TEXT_TRIGRAM_MEDIUM_QUERY_THRESHOLD: float = 0.42
    TEXT_TRIGRAM_LONG_QUERY_THRESHOLD: float = 0.35

    VISUAL_TRIGRAM_THRESHOLD: float = 0.25

    # ─────────────────────────────
    # OPENROUTER EMBEDDINGS
    # ─────────────────────────────
    OPENROUTER_API_KEY: str
    OPENROUTER_EMBED_URL: str = "https://openrouter.ai/api/v1/embeddings"
    EMBEDDING_MODEL: str = "qwen/qwen3-embedding-8b"
    EMBEDDING_BATCH_SIZE: int = 16
    EMBEDDING_TIMEOUT_SECONDS: int = 120
    EMBEDDING_MAX_RETRIES: int = 5
    EMBEDDING_RETRY_BASE_SECONDS: float = 2.0

    OPENROUTER_HTTP_REFERER: str = "http://localhost"
    OPENROUTER_APP_TITLE: str = "video-search-rag"

    # ─────────────────────────────
    # HYBRID SEARCH
    # ─────────────────────────────
    HYBRID_LIMIT_PER_SOURCE: int = 10
    HYBRID_RRF_K: int = 60

    HYBRID_WEIGHT_ENTITY: float = 3.0
    HYBRID_WEIGHT_LEXICAL: float = 2.0
    HYBRID_WEIGHT_VISUAL: float = 1.8
    HYBRID_WEIGHT_SEMANTIC: float = 1.0


    # ─────────────────────────────
    # EVALUATION
    # ─────────────────────────────
    eval_dataset_path: str = "evaluation/datasets/eval_questions_dev.jsonl"
    eval_report_dir: str = "evaluation/reports"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()