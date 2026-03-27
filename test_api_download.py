#!/usr/bin/env python3
"""测试通过 API 下载模型（下载前 100KB）"""
import asyncio
import httpx
import json

SERVER_URL = "http://localhost:8000"

async def test_download():
    print("=== 测试搜索模型 ===")
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{SERVER_URL}/admin/download/search?source=huggingface-mirror")
        models = resp.json()
        print(f"找到 {len(models)} 个模型")

        if not models:
            print("❌ 没有找到模型")
            return

        model = models[0]
        print(f"\n选择的模型: {model['name']}")
        print(f"  来源: {model['source']}")
        print(f"  大小: {model['file_size_mb_formatted']}")

        print("\n=== 开始下载（下载前100KB测试）===")

        # 准备请求数据
        payload = {
            "source": model["source"],
            "repo_id": model["repo_id"],
            "file_name": "qwen2.5-0.5b-instruct-q4_k_m.gguf"
        }

        # 发送请求
        async with client.stream(
            "POST",
            f"{SERVER_URL}/admin/download",
            json=payload,
            timeout=120.0
        ) as resp:
            print(f"响应状态: {resp.status_code}")

            if resp.status_code != 200:
                text = await resp.aread()
                print(f"❌ 请求失败: {text.decode()}")
                return

            # 读取 SSE 流
            print("\n=== 开始读取进度流 ===")
            line_count = 0
            total_downloaded = 0

            async for chunk in resp.aiter_bytes():
                text = chunk.decode('utf-8')
                for line in text.split('\n'):
                    if not line:
                        continue

                    line_count += 1
                    if line.startswith("data: "):
                        try:
                            data = json.loads(line[6:])
                            print(f"[{line_count}] {json.dumps(data, ensure_ascii=False)}")

                            if data.get("error"):
                                print(f"❌ 下载错误: {data['error']}")
                                return

                            if data.get("done"):
                                print(f"✅ 下载完成!")
                                break

                            if data.get("downloaded"):
                                total_downloaded = data["downloaded"]
                                # 下载 100KB 后停止测试
                                if total_downloaded >= 100 * 1024:
                                    print(f"\n✅ 已下载前 100KB，测试成功！")
                                    print("   （中断下载以节省流量）")
                                    break

                        except json.JSONDecodeError as e:
                            print(f"解析错误: {e}")

if __name__ == "__main__":
    asyncio.run(test_download())
