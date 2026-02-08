from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "C the Signs - Clinical Decision Support Agent"
    app_version: str = "0.1.0"

    google_cloud_project: str = Field(default="", alias="GOOGLE_CLOUD_PROJECT")
    google_cloud_location: str = Field(default="us-central1", alias="GOOGLE_CLOUD_LOCATION")
    vertex_model_name: str = Field(default="gemini-1.5-flash-002", alias="VERTEX_MODEL_NAME")

    chroma_persist_dir: str = Field(default="./chroma_db", alias="CHROMA_PERSIST_DIR")
    chroma_collection_name: str = Field(default="ng12_guidelines", alias="CHROMA_COLLECTION_NAME")
    patients_file: str = Field(default="./data/patients.json", alias="PATIENTS_FILE")

    rag_top_k: int = Field(default=5, alias="RAG_TOP_K")
    chat_history_turns: int = Field(default=6, alias="CHAT_HISTORY_TURNS")

    temperature_assessor: float = Field(default=0.1, alias="TEMPERATURE_ASSESSOR")
    temperature_chat: float = Field(default=0.2, alias="TEMPERATURE_CHAT")

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parent.parent

    @property
    def templates_dir(self) -> Path:
        return self.project_root / "templates"

    @property
    def resolved_patients_file(self) -> Path:
        return (self.project_root / self.patients_file).resolve()

    @property
    def resolved_chroma_dir(self) -> Path:
        return (self.project_root / self.chroma_persist_dir).resolve()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
