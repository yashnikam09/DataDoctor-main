from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    demo_database_url: str = "postgresql+psycopg://datadoctor:datadoctor@localhost:5434/datadoctor_demo"
    cors_origins: str = "http://localhost:5173"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    query_timeout_seconds: int = 8
    sample_row_limit: int = 1000
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
