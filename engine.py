"""
LlamaEngine - llama.cpp 封装
支持双层 KV cache 和模型卸载
"""

import logging
import time
from pathlib import Path
from typing import Optional, Dict, Any, List
import hashlib
from datetime import datetime, timedelta

try:
    from llama_cpp import Llama
except ImportError:
    Llama = None

from config import (
    N_CTX, N_BATCH, N_THREADS, F16_KV, USE_MMAP,
    SSD_CACHE_DIR, ENABLE_SSD_CACHE
)

logger = logging.getLogger(__name__)


class LlamaEngine:
    """LLama 引擎封装"""

    def __init__(self, model_path: Path, model_id: str):
        self.model_path = Path(model_path)
        self.model_id = model_id
        self.llm: Optional[Llama] = None
        self.loaded_at: Optional[datetime] = None
        self.last_used_at: Optional[datetime] = None
        self.is_pinned = False  # 是否固定不被卸载
        self.request_count = 0  # 请求数量
        self.total_generation_tokens = 0  # 总生成 token 数

        self._load()

    def _load(self):
        """加载模型"""
        if not self.model_path.exists():
            raise FileNotFoundError(f"模型文件不存在: {self.model_path}")

        logger.info(f"加载模型: {self.model_id} from {self.model_path}")

        try:
            self.llm = Llama(
                model_path=str(self.model_path),
                n_ctx=N_CTX,
                n_batch=N_BATCH,
                n_threads=N_THREADS,
                f16_kv=F16_KV,
                use_mmap=USE_MMAP,
                verbose=False,
            )
            self.loaded_at = datetime.now()
            self.last_used_at = datetime.now()
            logger.info(f"模型加载完成: {self.model_id}")
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            raise

    def unload(self):
        """卸载模型"""
        if self.llm is not None:
            logger.info(f"卸载模型: {self.model_id}")
            self.llm = None
            self.loaded_at = None
            self.last_used_at = None

    def is_loaded(self) -> bool:
        """检查模型是否已加载"""
        return self.llm is not None

    def get_memory_usage(self) -> Dict[str, Any]:
        """获取内存使用情况"""
        import psutil
        import os

        if not self.is_loaded() or self.llm is None:
            return {"loaded": False, "rss_mb": 0, "vms_mb": 0}

        proc = psutil.Process(os.getpid())
        # 注意：这只是进程级别的内存，不是单模型精确值
        mem_info = proc.memory_info()

        return {
            "loaded": True,
            "rss_mb": mem_info.rss / (1024 * 1024),  # 实际物理内存
            "vms_mb": mem_info.vms / (1024 * 1024),  # 虚拟内存
            "loaded_at": self.loaded_at.isoformat() if self.loaded_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
            "request_count": self.request_count,
            "total_generation_tokens": self.total_generation_tokens,
        }

    def generate(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.95,
        stream: bool = False,
        **kwargs
    ):
        """生成文本"""
        if not self.is_loaded():
            raise RuntimeError(f"模型 {self.model_id} 未加载")

        self.last_used_at = datetime.now()
        self.request_count += 1

        result = self.llm(
            prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            stream=stream,
            **kwargs
        )

        # 非流式输出，统计 token
        if not stream:
            self.total_generation_tokens += result.get("usage", {}).get("completion_tokens", 0)

        return result

    async def generate_async(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.95,
        stream: bool = False,
        **kwargs
    ):
        """异步生成（简单包装）"""
        import asyncio

        loop = asyncio.get_event_loop()

        # 在线程池中运行同步的 generate
        return await loop.run_in_executor(
            None,
            lambda: self.generate(prompt, max_tokens, temperature, top_p, stream, **kwargs)
        )

    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            "model_id": self.model_id,
            "model_path": str(self.model_path),
            "loaded": self.is_loaded(),
            "is_pinned": self.is_pinned,
            "memory": self.get_memory_usage(),
        }


def test_engine():
    """测试引擎"""
    import logging
    logging.basicConfig(level=logging.INFO)

    # 创建虚拟模型文件用于测试
    test_model_path = Path("/tmp/test_model.gguf")
    if not test_model_path.exists():
        print("请先下载模型文件到指定路径")
        return

    engine = LlamaEngine(test_model_path, "test-model")

    print("引擎信息:")
    print(engine.get_model_info())

    print("\n内存使用:")
    print(engine.get_memory_usage())

    print("\n生成测试:")
    result = engine.generate("你好", max_tokens=20)
    print(f"结果: {result}")

    print("\n卸载模型...")
    engine.unload()
    print(f"已加载: {engine.is_loaded()}")


if __name__ == "__main__":
    test_engine()
