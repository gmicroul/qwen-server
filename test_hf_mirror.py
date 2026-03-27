#!/usr/bin/env python3
import asyncio
import httpx

async def test_download():
    url = "https://hf-mirror.com/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"
    
    print(f"测试下载: {url}")
    
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        # HEAD 请求
        print("\n=== HEAD 请求 ===")
        try:
            head_resp = await client.head(url)
            print(f"状态: {head_resp.status_code}")
            print(f"Content-Length: {head_resp.headers.get('content-length', 'N/A')}")
        except Exception as e:
            print(f"HEAD 失败: {e}")
        
        # GET 请求（只下载前 1MB）
        print("\n=== GET 请求（前 1MB）===")
        try:
            downloaded = 0
            async with client.stream("GET", url) as response:
                response.raise_for_status()
                print(f"状态: {response.status_code}")
                print(f"Content-Length: {response.headers.get('content-length', 'N/A')}")
                
                async for chunk in response.aiter_bytes(1024*1024):
                    downloaded += len(chunk)
                    print(f"已下载: {downloaded / (1024*1024):.1f} MB")
                    break  # 只下载 1MB 测试
                    
            print(f"\n下载成功！总计: {downloaded / (1024*1024):.1f} MB")
        except Exception as e:
            print(f"下载失败: {e}")

if __name__ == "__main__":
    asyncio.run(test_download())
