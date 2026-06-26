"""配置管理模块 - 从环境变量和配置文件读取系统配置"""

import os
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()


class Config:
    """全局配置单例"""

    # DeepSeek API 配置
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    # 翻译配置
    MAX_REVISIONS: int = int(os.getenv("MAX_REVISIONS", "2"))
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "4000"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "200"))

    # 输出配置
    OUTPUT_FOLDER: str = os.getenv("OUTPUT_FOLDER", "./output")

    # 支持的文件扩展名
    SUPPORTED_EXTENSIONS: tuple = (".doc", ".docx", ".md", ".pdf")

    @classmethod
    def validate(cls) -> bool:
        """验证必要的配置是否存在"""
        if not cls.DEEPSEEK_API_KEY:
            raise ValueError(
                "DEEPSEEK_API_KEY 未设置。请在 .env 文件中配置或设置环境变量。"
            )
        return True


config = Config()
