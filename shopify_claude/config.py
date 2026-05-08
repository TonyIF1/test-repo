from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Shopify
    shopify_store_domain: str = Field(..., description="e.g. mystore.myshopify.com")
    shopify_access_token: str = Field(..., description="Admin API access token")
    shopify_webhook_secret: str = Field(..., description="Webhook HMAC secret")
    shopify_api_version: str = Field(default="2025-01", description="Shopify API version")

    # Claude / Anthropic
    anthropic_api_key: str = Field(..., description="Anthropic API key")
    claude_model: str = Field(default="claude-sonnet-4-6", description="Claude model to use")

    # Server
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    log_level: str = Field(default="info")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
