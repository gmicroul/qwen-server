"""
ModelManager - 模型管理器
实现 LRU、TTL、pinning 等功能
"""

import logging
import time
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from collections import OrderedDict

from config import (
    MODELS_DIR, MAX_LOADED_MODELS, MODEL_TTL_SECONDS,
    MAX_MEMORY_GB
)
from engine import LlamaEngine

logger = logging.getLogger(__name__)


class ModelManager:
    """模型管理器 - 支持 LRU、TTL、pinning"""

    def __init__(self):
        self.models: OrderedDict[str, LlamaEngine] = OrderedDict()
        self.lru_queue: OrderedDict[str, datetime] = OrderedDict()  # LRU 队列
        self.pinned_models: set[str] = set()  # 固定模型集合

        logger.info("ModelManager 初始化")

    def load_model(self, model_id: str, model_path: Optional[Path] = None) -> LlamaEngine:
        """加载模型（如果已加载则返回，否则加载新模型）"""

        # 如果模型已加载，更新 LRU
        if model_id in self.models:
            engine = self.models[model_id]
            self._update_lru(model_id)
            logger.info(f"模型已加载: {model_id}")
            return engine

        # 自动查找模型路径
        if model_path is None:
            model_path = self._find_model_path(model_id)

        if model_path is None or not model_path.exists():
            raise FileNotFoundError(f"未找到模型: {model_id}")

        # 检查是否需要卸载旧模型
        self._ensure_capacity()

        # 加载新模型
        logger.info(f"加载新模型: {model_id} from {model_path}")
        engine = LlamaEngine(model_path, model_id)
        self.models[model_id] = engine
        self._update_lru(model_id)

        # 如果之前标记为 pinned，设置 pin
        if model_id in self.pinned_models:
            engine.is_pinned = True

        return engine

    def _find_model_path(self, model_id: str) -> Optional[Path]:
        """自动查找模型文件"""
        # 支持的扩展名
        extensions = [".gguf", ".bin", ".safetensors"]

        for ext in extensions:
            path = MODELS_DIR / f"{model_id}{ext}"
            if path.exists():
                return path

        # 递归查找
        for ext in extensions:
            found = list(MODELS_DIR.rglob(f"*{ext}"))
            for f in found:
                if model_id in f.stem:
                    return f

        return None

    def unload_model(self, model_id: str):
        """卸载模型"""
        if model_id not in self.models:
            logger.warning(f"模型未加载: {model_id}")
            return

        engine = self.models[model_id]
        engine.unload()
        del self.models[model_id]

        if model_id in self.lru_queue:
            del self.lru_queue[model_id]

        logger.info(f"已卸载模型: {model_id}")

    def pin_model(self, model_id: str):
        """固定模型（不会被卸载）"""
        self.pinned_models.add(model_id)
        if model_id in self.models:
            self.models[model_id].is_pinned = True
        logger.info(f"已固定模型: {model_id}")

    def unpin_model(self, model_id: str):
        """取消固定模型"""
        self.pinned_models.discard(model_id)
        if model_id in self.models:
            self.models[model_id].is_pinned = False
        logger.info(f"已取消固定模型: {model_id}")

    def _update_lru(self, model_id: str):
        """更新 LRU 队列"""
        if model_id in self.lru_queue:
            del self.lru_queue[model_id]
        self.lru_queue[model_id] = datetime.now()

    def _ensure_capacity(self):
        """确保有足够容量加载新模型"""

        # 检查已加载数量
        while len(self.models) >= MAX_LOADED_MODELS:
            # 找到 LRU（最早使用）的未固定模型
            evict_candidate = None
            for model_id in reversed(list(self.lru_queue.keys())):
                if model_id in self.models and not self.models[model_id].is_pinned:
                    evict_candidate = model_id
                    break

            if evict_candidate:
                logger.info(f"容量不足，卸载 LRU 模型: {evict_candidate}")
                self.unload_model(evict_candidate)
            else:
                logger.warning("所有模型都已固定，无法卸载")
                break

        # 检查内存
        # 简化版本：实际应该用 psutil 检查总内存
        # 这里先依赖 max_loaded_models 限制

    def expire_idle_models(self):
        """过期空闲模型（TTL）"""
        now = datetime.now()
        ttl_seconds = MODEL_TTL_SECONDS

        models_to_unload = []
        for model_id, engine in self.models.items():
            # 跳过固定模型
            if engine.is_pinned:
                continue

            # 检查是否超时
            if engine.last_used_at:
                idle_seconds = (now - engine.last_used_at).total_seconds()
                if idle_seconds > ttl_seconds:
                    models_to_unload.append(model_id)

        for model_id in models_to_unload:
            logger.info(f"TTL 过期，卸载模型: {model_id}")
            self.unload_model(model_id)

    def get_model_info(self, model_id: str) -> Optional[dict]:
        """获取模型信息"""
        if model_id not in self.models:
            return None
        return self.models[model_id].get_model_info()

    def list_models(self) -> List[dict]:
        """列出所有模型信息"""
        models_info = []
        for model_id, engine in self.models.items():
            info = engine.get_model_info()
            models_info.append(info)
        return models_info

    def get_stats(self) -> dict:
        """获取统计信息"""
        return {
            "loaded_models": len(self.models),
            "pinned_models": len(self.pinned_models),
            "total_requests": sum(m.request_count for m in self.models.values()),
            "total_tokens": sum(m.total_generation_tokens for m in self.models.values()),
            "max_loaded_models": MAX_LOADED_MODELS,
            "ttl_seconds": MODEL_TTL_SECONDS,
        }


# 全局单例
_model_manager: Optional[ModelManager] = None


def get_model_manager() -> ModelManager:
    """获取模型管理器单例"""
    global _model_manager
    if _model_manager is None:
        _model_manager = ModelManager()
    return _model_manager


if __name__ == "__main__":
    # 测试
    import logging
    logging.basicConfig(level=logging.INFO)

    manager = ModelManager()

    try:
        # 加载模型（需要实际模型文件）
        engine = manager.load_model("qwen3.5-0.8b")
        print(manager.list_models())

        # 固定模型
        manager.pin_model("qwen3.5-0.8b")

        # 查看统计
        print(manager.get_stats())
    except FileNotFoundError as e:
        print(e)
