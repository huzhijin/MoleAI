"""
功能：MoleAI 后端应用配置
作用：管理环境变量和全局配置
创建时间：2026-02-26
最后修改：2026-02-26
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "MoleAI"
    debug: bool = True

    database_url: str = "sqlite:///./data/moleai.db"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"

    ncbi_email: str = ""
    ncbi_api_key: str = ""

    cors_origins: list[str] = ["http://localhost:3000"]

    class Config:
        env_file = ".env"


settings = Settings()
