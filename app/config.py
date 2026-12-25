from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Aegis LLM Gateway"
    app_env: str = "development"
    log_level: str = "INFO"

    admin_api_key: str = "change-me-admin-key"

    database_url: str = "sqlite:///./aegis.db"
    redis_url: str = "redis://localhost:6379/0"

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    anthropic_api_key: str = ""
    anthropic_base_url: str = "https://api.anthropic.com/v1"
    ollama_base_url: str = "http://localhost:11434"

    default_rpm_limit: int = 60
    circuit_failure_threshold: int = 3
    circuit_recovery_seconds: float = 30.0
    max_retries: int = 2
    retry_backoff_seconds: float = 0.5
    request_timeout_seconds: float = 45.0

    otel_service_name: str = "aegis-llm-gateway"
    otel_exporter_otlp_endpoint: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
