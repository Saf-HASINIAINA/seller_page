import os
from typing import List, Optional
from functools import lru_cache
from dotenv import load_dotenv

# Charger .env automatiquement (en dev)
load_dotenv()

class Settings:
    # Supabase / PostgreSQL
    DB_USER: str = os.getenv("DB_USER", "postgres")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: str = os.getenv("DB_PORT", "5432")
    DB_NAME: str = os.getenv("DB_NAME", "postgres")
    DATABASE_URL: str = os.getenv("DATABASE_URL")

    # FastAPI
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    API_DEBUG: bool = os.getenv("API_DEBUG", "False").lower() == "true"
    API_SECRET_KEY: str = os.getenv("API_SECRET_KEY")
    API_BASE_URL: str = os.getenv("API_BASE_URL", f"http://{API_HOST}:{API_PORT}")

    # Sécurité
    API_TOKENS: List[str] = os.getenv("API_TOKENS", "").split(",")

    # CORS
    ALLOWED_ORIGINS: List[str] = os.getenv("ALLOWED_ORIGINS", "").split(",")

    # Facebook
    FACEBOOK_APP_ID: Optional[str] = os.getenv("FACEBOOK_APP_ID")
    FACEBOOK_APP_SECRET: Optional[str] = os.getenv("FACEBOOK_APP_SECRET")
    FACEBOOK_VERIFY_TOKEN: Optional[str] = os.getenv("FACEBOOK_VERIFY_TOKEN")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "logs/api.log")

    # Environnement
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # Supabase URL
    @property
    def supabase_url(self) -> str:
        return f"https://{self.DB_HOST}"

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT.lower() == "development"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
