#!/usr/bin/env python3
import sys
from llama_cpp import Llama

MODEL_PATH = "/home/user/.openclaw/workspace/qwen-server/models/qwen3.5-0.8b.gguf"

print(f"尝试加载模型: {MODEL_PATH}")
print("-" * 60)

try:
    llm = Llama(
        model_path=MODEL_PATH,
        n_ctx=4096,
        n_batch=512,
        n_threads=4,
        f16_kv=True,
        use_mmap=True,
        verbose=True,
    )
    print("-" * 60)
    print("模型加载成功！")

    print("\n测试生成...")
    result = llm("你好", max_tokens=20, stream=False)
    print(f"结果: {result['choices'][0]['text']}")

except Exception as e:
    print(f"\n错误: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
