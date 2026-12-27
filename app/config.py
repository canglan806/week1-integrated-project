import os
from pathlib import Path

from dotenv import load_dotenv

# 加载 week1_experiments_local/integrated_project/.env
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _resolve(path: str) -> str:
    p = Path(path)
    return str(p if p.is_absolute() else (Path(__file__).resolve().parent.parent / p).resolve())


class Config:
    """应用总配置 - 所有可配置项集中管理"""

    # ==========================================
    # 大模型配置
    # ==========================================
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    BASE_URL = (
        os.getenv("BASE_URL")
        or os.getenv("DEEPSEEK_BASE_URL")
        or "https://api.deepseek.com/v1"
    )
    DEEPSEEK_BASE_URL = BASE_URL

    # ==========================================
    # 服务器配置
    # ==========================================
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", 8000))

    # ==========================================
    # 对话配置
    # ==========================================
    MAX_HISTORY = int(os.getenv("MAX_HISTORY", 20))
    DEFAULT_TEMPERATURE = float(os.getenv("DEFAULT_TEMPERATURE", 0.7))

    # ==========================================
    # RAG / Chroma 配置
    # ==========================================
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "./models/AI-ModelScope/bge-base-zh-v1___5")
    KNOWLEDGE_BASE_DIR = _resolve(os.getenv("KNOWLEDGE_BASE_DIR", "knowledge_base"))
    CHROMA_DB_DIR = _resolve(os.getenv("CHROMA_DB_DIR", "chroma_db"))
    RAG_TOP_K = int(os.getenv("RAG_TOP_K", 3))

    @classmethod
    def validate(cls) -> bool:
        """验证必要配置项是否存在"""
        if not cls.DEEPSEEK_API_KEY:
            print("?? 警告：DEEPSEEK_API_KEY 未配置")
            return False
        return True


# 创建全局配置实例
config = Config()
