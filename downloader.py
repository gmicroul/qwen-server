"""
模型下载器 - 支持实时进度显示
"""

import logging
import os
import hashlib
import asyncio
import aiofiles
from pathlib import Path
from typing import List, Dict, Optional, Any, Callable
from enum import Enum
from dataclasses import dataclass

import httpx
from fastapi import HTTPException

logger = logging.getLogger(__name__)

MODELS_DIR = Path("/home/user/.openclaw/workspace/qwen-server/models")


class ModelSource(Enum):
    """模型源"""
    HUGGINGFACE = "huggingface"
    HUGGINGFACE_MIRROR = "huggingface-mirror"  # HuggingFace 镜像
    MODELSCOPE = "modelscope"  # 魔塔社区


@dataclass
class ModelInfo:
    """模型信息"""
    source: ModelSource
    repo_id: str
    name: str
    description: str = ""
    file_size: int = 0
    file_name: str = ""


# ========== 预定义模型列表 ==========

PREDEFINED_MODELS: List[ModelInfo] = [
    # HuggingFace 模型
    ModelInfo(
        source=ModelSource.HUGGINGFACE,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="Qwen2.5 0.5B (GGUF, Q4_K_M)",
        description="轻量级 Qwen2.5 模型",
        file_name="qwen2.5-0.5b-instruct-q4_k_m.gguf",
        file_size=380_000_000
    ),
    ModelInfo(
        source=ModelSource.HUGGINGFACE,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="Qwen2.5 0.5B (GGUF, Q8_0)",
        description="高精度版本",
        file_name="qwen2.5-0.5b-instruct-q8_0.gguf",
        file_size=530_000_000
    ),
    ModelInfo(
        source=ModelSource.HUGGINGFACE,
        repo_id="Qwen/Qwen2.5-3B-Instruct-GGUF",
        name="Qwen2.5 3B (GGUF, Q4_K_M)",
        description="中等规模模型",
        file_name="qwen2.5-3b-instruct-q4_k_m.gguf",
        file_size=2_000_000_000
    ),

    # HuggingFace 镜像（国内可访问）⭐
    ModelInfo(
        source=ModelSource.HUGGINGFACE_MIRROR,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="Qwen2.5 0.5B (HF镜像, Q4_K_M)",
        description="HuggingFace 镜像，国内可访问",
        file_name="qwen2.5-0.5b-instruct-q4_k_m.gguf",
        file_size=380_000_000
    ),
    ModelInfo(
        source=ModelSource.HUGGINGFACE_MIRROR,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="Qwen2.5 0.5B (HF镜像, Q8_0)",
        description="HuggingFace 镜像高精度版",
        file_name="qwen2.5-0.5b-instruct-q8_0.gguf",
        file_size=530_000_000
    ),
    ModelInfo(
        source=ModelSource.HUGGINGFACE_MIRROR,
        repo_id="Qwen/Qwen2.5-3B-Instruct-GGUF",
        name="Qwen2.5 3B (HF镜像, Q4_K_M)",
        description="HuggingFace 镜像中等规模",
        file_name="qwen2.5-3b-instruct-q4_k_m.gguf",
        file_size=2_000_000_000
    ),

    # ModelScope（魔塔社区）模型
    ModelInfo(
        source=ModelSource.MODELSCOPE,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="Qwen2.5 0.5B (魔塔, Q4_K_M)",
        description="魔塔社区分发版，国内下载更快",
        file_name="qwen2.5-0.5b-instruct-q4_k_m.gguf",
        file_size=380_000_000
    ),
    ModelInfo(
        source=ModelSource.MODELSCOPE,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="Qwen2.5 0.5B (魔塔, Q8_0)",
        description="魔塔社区高精度版本",
        file_name="qwen2.5-0.5b-instruct-q8_0.gguf",
        file_size=530_000_000
    ),
    ModelInfo(
        source=ModelSource.MODELSCOPE,
        repo_id="Qwen/Qwen2.5-3B-Instruct-GGUF",
        name="Qwen2.5 3B (魔塔, Q4_K_M)",
        description="中等规模模型（魔塔版）",
        file_name="qwen2.5-3b-instruct-q4_k_m.gguf",
        file_size=2_000_000_000
    ),
    ModelInfo(
        source=ModelSource.MODELSCOPE,
        repo_id="Qwen/Qwen2.5-7B-Instruct-GGUF",
        name="Qwen2.5 7B (魔塔, Q4_K_M)",
        description="更大模型，性能更强",
        file_name="qwen2.5-7b-instruct-q4_k_m.gguf",
        file_size=4_500_000_000
    ),
]


class ModelDownloader:
    """模型下载器 - 支持实时进度"""

    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=1800.0,  # 30分钟超时（ModelScope 可能慢）
            follow_redirects=True,
            limits=httpx.Limits(max_keepalive_connections=5)
        )
        self.active_downloads = {}  # 追踪活跃下载

    async def search_models(self, query: str = "", source: Optional[ModelSource] = None) -> List[Dict]:
        """搜索模型"""
        results = []

        for model in PREDEFINED_MODELS:
            if source and model.source != source:
                continue
            if query and query.lower() not in model.name.lower():
                continue

            results.append({
                "source": model.source.value,
                "repo_id": model.repo_id,
                "name": model.name,
                "description": model.description,
                "file_name": model.file_name,
                "file_size_mb": model.file_size // (1024 * 1024),
                "file_size_mb_formatted": f"{model.file_size / (1024 * 1024):.1f} MB"
            })

        return sorted(results, key=lambda x: x["file_size_mb"])

    def get_download_url(self, model: ModelInfo) -> str:
        """获取下载 URL"""
        if model.source == ModelSource.HUGGINGFACE:
            return f"https://huggingface.co/{model.repo_id}/resolve/main/{model.file_name}"
        elif model.source == ModelSource.HUGGINGFACE_MIRROR:
            # 使用 HF-Mirror（国内镜像）
            return f"https://hf-mirror.com/{model.repo_id}/resolve/main/{model.file_name}"
        elif model.source == ModelSource.MODELSCOPE:
            # ModelScope 文件下载端点
            return f"https://modelscope.cn/api/v1/models/{model.repo_id}/repo?path={model.file_name}"
        else:
            raise ValueError(f"未知模型源: {model.source}")

    async def download_model(
        self,
        source: str,
        repo_id: str,
        file_name: str,
        progress_callback: Optional[Callable[[float, int, int, float], None]] = None
    ) -> str:
        """下载模型（带实时进度）"""
        model_enum = ModelSource(source)
        model = ModelInfo(
            source=model_enum,
            repo_id=repo_id,
            name="download",
            file_name=file_name
        )

        output_path = MODELS_DIR / file_name

        if output_path.exists():
            logger.info(f"模型已存在: {output_path}")
            return str(output_path)

        # 获取下载 URL
        url = self.get_download_url(model)
        logger.info(f"开始下载: {url}")

        # 临时文件
        temp_path = output_path.with_suffix('.tmp')

        try:
            # 方法1: 尝试用 HEAD 获取文件大小
            total_size = 0
            try:
                head_resp = await self.client.head(url, timeout=60.0)
                total_size = int(head_resp.headers.get("content-length", 0))
                logger.info(f"文件总大小 (HEAD): {total_size / (1024*1024):.1f} MB")
            except Exception as e:
                logger.warning(f"HEAD 请求失败: {e}，将使用 GET 获取大小")
            
            downloaded = 0
            chunk_size = 1024 * 1024  # 1MB
            start_time = asyncio.get_event_loop().time()
            last_progress_time = start_time

            # 开始下载
            async with self.client.stream("GET", url) as response:
                response.raise_for_status()

                # 如果 HEAD 失败，从响应头获取大小
                if total_size == 0:
                    total_size = int(response.headers.get("content-length", 0))
                    if total_size > 0:
                        logger.info(f"文件总大小 (GET): {total_size / (1024*1024):.1f} MB")
                    else:
                        logger.warning("无法获取文件大小，将显示相对进度")
                        # 预估大小（如果有预定义的话）
                        if hasattr(model, 'file_size') and model.file_size > 0:
                            total_size = model.file_size
                            logger.info(f"使用预定义大小: {total_size / (1024*1024):.1f} MB")

                async with aiofiles.open(temp_path, "wb") as f:
                    async for chunk in response.aiter_bytes(chunk_size):
                        await f.write(chunk)
                        downloaded += len(chunk)

                        # 实时进度回调
                        if progress_callback and total_size > 0:
                            progress = downloaded / total_size
                            current_time = asyncio.get_event_loop().time()
                            elapsed = current_time - last_progress_time
                            
                            # 至少每 0.5 秒更新一次
                            if elapsed >= 0.5:
                                total_elapsed = current_time - start_time
                                speed = downloaded / total_elapsed if total_elapsed > 0 else 0
                                progress_callback(progress, downloaded, total_size, speed)
                                last_progress_time = current_time

            # 最终进度
            if progress_callback and total_size > 0:
                final_time = asyncio.get_event_loop().time()
                total_elapsed = final_time - start_time
                avg_speed = downloaded / total_elapsed if total_elapsed > 0 else 0
                progress_callback(1.0, downloaded, total_size, avg_speed)

            # 重命名为最终文件名
            temp_path.rename(output_path)

            logger.info(f"下载完成: {output_path} ({downloaded / (1024*1024):.1f} MB)")

            return str(output_path)

        except HTTPException:
            raise
        except Exception as e:
            # 清理临时文件
            if temp_path.exists():
                temp_path.unlink()
            logger.error(f"下载失败: {e}")
            raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")

    async def list_local_models(self) -> List[Dict]:
        """列出本地模型"""
        models = []

        for file in MODELS_DIR.glob("*.gguf"):
            file_size = file.stat().st_size
            models.append({
                "name": file.name,
                "path": str(file),
                "file_size_mb": file_size // (1024 * 1024),
                "file_size_mb_formatted": f"{file_size / (1024*1024):.1f} MB"
            })

        return sorted(models, key=lambda x: x["file_size_mb"], reverse=True)

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()


# 全局下载器
_downloader: Optional[ModelDownloader] = None
_download_lock = asyncio.Lock()


async def get_downloader() -> ModelDownloader:
    """获取下载器单例"""
    global _downloader
    async with _download_lock:
        if _downloader is None:
            _downloader = ModelDownloader()
    return _downloader


async def cleanup_downloader():
    """清理下载器"""
    global _downloader
    if _downloader:
        await _downloader.close()
        _downloader = None
