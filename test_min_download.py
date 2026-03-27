#!/usr/bin/env python3
"""简单测试下载（下载 10KB）"""
import asyncio
import sys
sys.path.insert(0, '/home/user/.openclaw/workspace/qwen-server')

from downloader import ModelDownloader

async def test_small_download():
    downloader = ModelDownloader()

    from downloader import ModelInfo, ModelSource
    model = ModelInfo(
        source=ModelSource.HUGGINGFACE_MIRROR,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="test",
        file_size=1024 * 100,  # 只下载 100KB 测试
        file_name="test_small_download.tmp"
    )

    print("开始下载测试...")
    try:
        path = await downloader.download_model(
            "huggingface-mirror",
            "Qwen/Qwen2.5-0.5B-Instruct-GGUF",
            "qwen2.5-0.5b-instruct-q4_k_m.gguf",
            None  # 没有回调
        )
        print(f"下载完成: {path}")
    except Exception as e:
        print(f"下载失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await downloader.close()

asyncio.run(test_small_download())
