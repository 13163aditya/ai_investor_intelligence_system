import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./investor_intelligence.db")
    FAISS_INDEX_PATH: str = os.getenv("FAISS_INDEX_PATH", "./data/faiss_index")

    class Config:
        env_file = ".env"

settings = Settings()
os.makedirs(settings.FAISS_INDEX_PATH, exist_ok=True)