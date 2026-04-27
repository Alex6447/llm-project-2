from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    TELEGRAM_BOT_TOKEN: str
    OPENROUTER_API_KEY: str
    MODEL: str = "openai/gpt-oss-20b:free"
    STT_MODEL: str = "base"
    DB_URL: str = "postgresql://postgres:postgres@localhost:5432/app"
    CHROMA_PATH: str = "./data/chroma"
    LOG_FILE_PATH: str = "./logs/app.log"
    LOG_LEVEL: str = "INFO"


