from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Smart Email Automation Assistant"
    VERSION: str = "1.0.0"
    DATABASE_URL: str = "sqlite:///./email_assistant.db"
    ENABLE_AUTO_DISPATCH: bool = False
    GEMINI_API_KEY: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()