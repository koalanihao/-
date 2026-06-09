"""应用配置"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "mysql+asyncmy://root:koala@localhost:3306/wuguan_kefu"
    AMAP_API_KEY: str = ""
    API_KEY: str = "wuguan-kefu-2026-secret-key"
    CHROMA_PERSIST_DIR: str = "../rag/chroma_db"
    LOG_LEVEL: str = "INFO"

    # DashScope 从环境变量读取
    DASHSCOPE_API_KEY: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
