"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # API Keys
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # JWT Configuration
    jwt_secret_key: str = "dev-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 30

    # Mock OAuth2 settings
    oauth2_client_id: str = "enterprise-agent-client"
    oauth2_client_secret: str = "client-secret-12345"

    # Integration endpoints
    rest_api_base_url: str = "http://localhost:8001"
    soap_api_base_url: str = "http://localhost:8002"

    # LLM provider choice: "openai" or "anthropic"
    llm_provider: str = "openai"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
