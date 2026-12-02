
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # Security & Auth
    SECRET_KEY: str = "aura_rag_default_dev_secret_key_needs_replacement_in_production_32chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Server & Networking
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    FRONTEND_PORT: int = 3000
    ALLOWED_ORIGINS: list[str] | str = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, list):
            return v
        return ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Database Configuration
    DATABASE_URL: str = "postgresql+asyncpg://aura:aurapassword@localhost:5432/aura_rag"
    SQLITE_DATABASE_URL: str = "sqlite+aiosqlite:///./aura_rag.db"
    USE_SQLITE_FALLBACK: bool = True

    @property
    def async_database_url(self) -> str:
        if self.USE_SQLITE_FALLBACK:
            return self.SQLITE_DATABASE_URL
        return self.DATABASE_URL

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Vector Store Backend: "pgvector", "memory", "qdrant"
    VECTOR_STORE_BACKEND: str = "memory"
    PGVECTOR_COLLECTION_NAME: str = "aura_rag_vectors"
    VECTOR_DIMENSION: int = 1024

    # Providers
    DEFAULT_LLM_PROVIDER: str = "mock"
    DEFAULT_LLM_MODEL: str = "gemini-1.5-pro"
    EMBEDDING_PROVIDER: str = "mock"
    EMBEDDING_MODEL_NAME: str = "BAAI/bge-m3"
    RERANKER_PROVIDER: str = "mock"
    SEARCH_FALLBACK_PROVIDER: str = "mock"

    # API Keys (optional if using mock or local)
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    TAVILY_API_KEY: str = ""
    BRAVE_SEARCH_API_KEY: str = ""

    # Confidence Thresholds
    CONFIDENCE_THRESHOLD_HIGH: float = 0.75
    CONFIDENCE_THRESHOLD_MEDIUM: float = 0.50
    ENABLE_AUTO_WEB_FALLBACK: bool = True


settings = Settings()
