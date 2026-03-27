#!/usr/bin/env python3
"""测试下载功能"""
import asyncio
import sys
sys.path.insert(0, '/home/user/.openclaw/workspace/qwen-server')

from downloader import ModelDownloader, ModelSource

async def test_download():
    downloader = ModelDownloader()

    # 测试搜索
    print("=== 测试搜索 ===")
    models = await downloader.search_models("0.5B", ModelSource.HUGGINGFACE_MIRROR)
    for m in models[:3]:
        print(f"  {m['name']} - {m['file_size_mb_formatted']}")

    # 测试 URL 生成
    print("\n=== 测试 URL 生成 ===")
    from downloader import ModelInfo
    model = ModelInfo(
        source=ModelSource.HUGGINGFACE_MIRROR,
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        name="test",
        file_name="qwen2.5-0.5b-instruct-q4_k_m.gguf"
    )
    url = downloader.get_download_url(model)
    print(f"  URL: {url}")

    # 测试 HEAD 请求
    print("\n=== 测试 HEAD 请求 ===")
    try:
        resp = await downloader.client.head(url, timeout=30.0)
        print(f"  状态码: {resp.status_code}")
        print(f"  Content-Length: {resp.headers.get('content-length', 'N/A')}")
        print(f"  Content-Type: {resp.headers.get('content-type', 'N/A')}")
    except Exception as e:
        print(f"  失败: {e}")

    # 测试 GET 请求（只下载前 1MB）
    print("\n=== 测试 GET 请求（前 1MB） ===")
    try:
        async with downloader.client.stream("GET", url) as response:
            response.raise_for_status()
            total = int(response.headers.get("content-length", 0))
            print(f"  总大小: {total / (1024*1024):.1f} MB")

            downloaded = 0
            chunk_size = 1024 * 1024
            async for chunk in response.aiter_bytes(chunk_size):
                downloaded += len(chunk)
                print(f"  已下载: {downloaded / (1024*1024):.1f} MB")
                if downloaded >= chunk_size:
                    print(f"  ✅ 前 1MB 下载成功！")
                    break
    except Exception as e:
        print(f"  失败: {e}")

    await downloader.close()

if __name__ == "__main__":
    asyncio.run(test_download())
