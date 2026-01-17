from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4

    database_url: str = "postgresql+asyncpg://autocoder:autocoder@localhost:5432/autocoder"
    database_pool_size: int = 20
    database_max_overflow: int = 10

    redis_url: str = "redis://localhost:6379/0"
    redis_cache_ttl: int = 3600

    secret_key: str = "change-this-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 1440
    allowed_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"])

    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "qwen2.5-coder:7b"
    ollama_timeout: int = 300

    lm_studio_base_url: str = "http://localhost:1234"
    lm_studio_enabled: bool = False

    anthropic_api_key: Optional[str] = None
    claude_model: str = "claude-3-5-sonnet-20240620"
    claude_max_tokens: int = 4096

    google_api_key: Optional[str] = None
    gemini_model: str = "gemini-1.5-flash"
    gemini_max_tokens: int = 8192

    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4-turbo-preview"
    openai_max_tokens: int = 4096

    llm_routing_strategy: str = "cost_optimized"
    llm_fallback_enabled: bool = True
    llm_local_first: bool = True
    llm_max_retries: int = 3

    rag_enabled: bool = True
    rag_vector_db: str = "pgvector"
    rag_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    rag_chunk_size: int = 1000
    rag_chunk_overlap: int = 200
    rag_top_k: int = 5
    rag_similarity_threshold: float = 0.7

    agent_max_iterations: int = 50
    agent_timeout: int = 600
    agent_parallel_execution: bool = True
    agent_max_parallel: int = 3

    mcp_enabled: bool = True
    mcp_timeout: int = 30
    mcp_max_retries: int = 3

    web_search_enabled: bool = True
    web_search_provider: str = "duckduckgo"
    web_search_max_results: int = 10

    playwright_enabled: bool = True
    playwright_headless: bool = True
    playwright_timeout: int = 30000

    git_enabled: bool = True
    git_auto_commit: bool = False
    git_auto_push: bool = False

    test_auto_run: bool = True
    test_coverage_threshold: int = 80
    test_framework: str = "pytest"

    prometheus_enabled: bool = True
    prometheus_port: int = 9090
    sentry_dsn: Optional[str] = None
    sentry_traces_sample_rate: float = 0.1

    log_format: str = "json"
    log_file: str = "logs/autocoder.log"
    log_rotation: str = "1 day"
    log_retention: str = "30 days"

    max_file_size: int = 10485760
    allowed_extensions: List[str] = Field(
        default_factory=lambda: [".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".yaml", ".yml", ".toml", ".md", ".txt"]
    )
    workspace_root: str = "/workspace"

    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60
    rate_limit_per_hour: int = 1000

    cache_enabled: bool = True
    cache_llm_responses: bool = True
    cache_rag_embeddings: bool = True
    cache_web_search: bool = True

    cost_tracking_enabled: bool = True
    cost_budget_daily: float = 10.00
    cost_budget_monthly: float = 300.00
    cost_alert_threshold: float = 0.8

    self_healing_enabled: bool = True
    auto_testing_enabled: bool = True
    auto_documentation_enabled: bool = False
    auto_optimization_enabled: bool = False

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, v: str | List[str]) -> List[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v


settings = Settings()
