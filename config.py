"""
配置管理
"""

from pathlib import Path
from typing import Optional
import os

# 目录配置
BASE_DIR = Path(__file__).parent
MODELS_DIR = BASE_DIR / "models"
CACHE_DIR = BASE_DIR / "cache"
LOGS_DIR = BASE_DIR / "logs"
SSD_CACHE_DIR = CACHE_DIR / "kv_cache"

# 确保目录存在
for dir_path in [MODELS_DIR, CACHE_DIR, LOGS_DIR, SSD_CACHE_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# 服务器配置
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_PREFIX = "/v1"

# 模型配置
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "qwen3.5-0.8b")
N_CTX = int(os.getenv("N_CTX", "4096"))
N_BATCH = int(os.getenv("N_BATCH", "512"))
N_THREADS = int(os.getenv("N_THREADS", "4"))  # 一加6T 用 4 个线程左右最优
F16_KV = os.getenv("F16_KV", "true").lower() == "true"
USE_MMAP = os.getenv("USE_MMAP", "true").lower() == "true"

# 缓存配置
HOT_CACHE_MAX_SIZE_GB = float(os.getenv("HOT_CACHE_MAX_SIZE_GB", "0.8"))  # 800MB
ENABLE_SSD_CACHE = os.getenv("ENABLE_SSD_CACHE", "true").lower() == "true"
SSD_CACHE_MAX_SIZE_GB = float(os.getenv("SSD_CACHE_MAX_SIZE_GB", "2.0"))

# 模型管理配置
MAX_LOADED_MODELS = int(os.getenv("MAX_LOADED_MODELS", "2"))
MODEL_TTL_SECONDS = int(os.getenv("MODEL_TTL_SECONDS", "600"))  # 10分钟无活动则卸载
DEFAULT_KEEP_ALIVE = int(os.getenv("DEFAULT_KEEP_ALIVE", "-1"))

# 内存限制
MAX_MEMORY_GB = float(os.getenv("MAX_MEMORY_GB", "5.0"))  # 一加6T 6GB 内存，留1GB给系统

# 日志配置
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# OpenAI 兼容
ENABLE_ANALYTICS = False
ENABLE_TELEMETRY = False

# 打印配置
def print_config():
    import logging
    logging.basicConfig(level=LOG_LEVEL)
    logger = logging.getLogger(__name__)
    logger.info("=" * 60)
    logger.info("Qwen Server 配置")
    logger.info("=" * 60)
    logger.info(f"API: http://{API_HOST}:{API_PORT}")
    logger.info(f"模型目录: {MODELS_DIR}")
    logger.info(f"SSD 缓存: {SSD_CACHE_DIR}")
    logger.info(f"上下文长度: {N_CTX}")
    logger.info(f"线程数: {N_THREADS}")
    logger.info(f"最大加载模型: {MAX_LOADED_MODELS}")
    logger.info(f"内存限制: {MAX_MEMORY_GB} GB")
    logger.info("=" * 60)
