from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Union
import json

class Settings(BaseSettings):
    PROJECT_NAME: str = "Sentinel AI"
    VERSION: str = "0.3.0"
    API_V1_STR: str = "/api/v1"
    
    # Environment
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    ALLOWED_ORIGINS: str = '["http://localhost:5173", "http://localhost:3000"]'

    @property
    def cors_origins(self) -> List[str]:
        try:
            return json.loads(self.ALLOWED_ORIGINS)
        except Exception:
            return ["*"]

    # SQLite Database Configuration
    DATABASE_URL: str = "sqlite:///./data/sentinel.db"
    
    # LLM Settings
    LLM_PROVIDER: str = "groq"
    GROQ_API_KEY: str = ""
    GROQ_MODEL_NAME: str = "llama-3.1-8b-instant"
    
    # Embedding Settings
    EMBEDDING_MODEL_NAME: str = "BAAI/bge-small-en-v1.5"
    FAISS_INDEX_PATH: str = "data/faiss_index.bin"
    METADATA_PATH: str = "data/metadata.json"

    # RAG Chunking Settings
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50

    # Search Settings
    TOP_K_RESULTS: int = 3

    # Retrieval Settings
    RRF_K: int = 60
    DEFAULT_RETRIEVAL_STRATEGY: str = "hybrid"
    RETRIEVAL_DEBUG_HISTORY: int = 10

    # Directories
    SAMPLE_DATA_DIR: str = "sample_data"
    UPLOADS_DIR: str = "uploads"
    DATA_DIR: str = "data"

    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True)

settings = Settings()
