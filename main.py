"""
Qwen Server - 主入口
"""

import logging
import asyncio
from contextlib import asynccontextmanager

import uvicorn

from api import app
from model_manager import get_model_manager
from config import print_config, API_HOST, API_PORT, LOG_LEVEL

logging.basicConfig(
    level=LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    """应用生命周期管理"""
    logger.info("Qwen Server 启动中...")

    # 启动后台任务
    expire_task = asyncio.create_task(expire_task_loop())

    yield

    # 清理
    expire_task.cancel()
    try:
        await expire_task
    except asyncio.CancelledError:
        pass


async def expire_task_loop():
    """后台任务：定期清理空闲模型"""
    manager = get_model_manager()
    while True:
        try:
            await asyncio.sleep(60)  # 每分钟检查一次
            manager.expire_idle_models()
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"过期任务失败: {e}")


# 设置生命周期
app.router.lifespan_context = lifespan


def main():
    """启动服务器"""
    print_config()

    logger.info("启动 Qwen Server...")

    uvicorn.run(
        "api:app",
        host=API_HOST,
        port=API_PORT,
        reload=False,
        log_level=LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    main()
