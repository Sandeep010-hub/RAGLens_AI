import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    NEXT_PUBLIC_SUPABASE_URL: str
    SUPABASE_SERVICE_ROLE_KEY: str
    GEMINI_API_KEY: str
    API_SECRET_KEY: str
    ENVIRONMENT: str = "development"

    # Resolves to the root .env file in the monorepo from apps/api/app/core/
    model_config = SettingsConfigDict(
        env_file=os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../.env")), 
        extra="ignore"
    )

settings = Settings()
