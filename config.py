import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "Hacker Agent"
    API_V1_STR: str = "/api/v1"

    # Session & Workspace
    WORKSPACES_DIR: str = os.path.join(os.getcwd(), "workspaces")

    # LLM Settings
    CEREBRAS_API_KEY: str | None = None

    class Config:
        case_sensitive = True


settings = Settings()
