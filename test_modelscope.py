#!/usr/bin/env python3
"""
测试 ModelScope 下载
"""

import asyncio
import sys
sys.path.insert(0, '/home/user/.openclaw/workspace/qwen-server')

from downloader import ModelDownloader, ModelSource, ModelInfo


async def test_download():
    downloader = ModelDownloader()

    # 测试 ModelScope 下载 URL
    model = ModelInfo(
        source=ModelSource.MODELSCOPE,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="Test",
        file_name="qwen2.5-0.5b-instruct-q4_k_m.gguf",
        file_size=380_000_000
    )

    url = downloader.get_download_url(model)
    print(f"ModelScope 下载 URL: {url}")

    # 测试 HEAD 请求
    import httpx
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        try:
            resp = await client.head(url)
            print(f"HEAD 状态: {resp.status_code}")
            print(f"Content-Length: {resp.headers.get('content-length', 'N/A')}")
        except Exception as e:
            print(f"下载失败: {e}")

    await downloader.close()


if __name__ == "__main__":
    asyncio.run(test_download())
