from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./smartinbox.db"
    jwt_secret: str = "dev-only-change-this-secret"
    jwt_expire_minutes: int = 30
    cookie_secure: bool = False
    cookie_samesite: str = "strict"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:1.5b-instruct"
    ollama_timeout_seconds: int = 90
    max_import_mb: int = 5
    max_import_messages: int = 2000
    classifier_backend: str = "rules"
    models_dir: str = "ai/models"
    log_level: str = "INFO"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost/api/connectors/gmail/callback"
    token_encryption_key: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
