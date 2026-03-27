"""
FastAPI API 路由 - OpenAI 兼容 + 模型下载
"""

import logging
import json
import asyncio
from typing import List, Optional, Dict
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import API_PREFIX, DEFAULT_MODEL, DEFAULT_KEEP_ALIVE
from model_manager import get_model_manager

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Qwen Server",
    description="轻量级 LLM 服务器（oMLX 风格）",
    version="1.0.0"
)

# 静态文件支持
app.mount("/static", StaticFiles(directory="static"), name="static")

# 导入管理面板路由
from admin_ui import router as ui_router
app.include_router(ui_router)

# 导入聊天界面路由
from chat_ui import router as chat_router
app.include_router(chat_router)


# ========== 测试页面 ==========

@app.get("/test-download", response_class=HTMLResponse)
async def test_download_page():
    """下载测试页面"""
    with open("static/test_download.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/debug-models", response_class=HTMLResponse)
async def debug_models_page():
    """模型选择调试页面"""
    with open("static/debug-models.html", "r", encoding="utf-8") as f:
        return f.read()


# ========== 请求/响应模型 ==========

class Message(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[Message]
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=1, le=4096)
    top_p: float = Field(default=0.95, ge=0.0, le=1.0)
    stream: bool = False


class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[dict]
    usage: dict


# ========== 辅助函数 ==========

def build_prompt(messages: List[Message], model: str) -> str:
    """构建提示词（Qwen2.5/3.5 格式）"""
    prompt = ""
    for msg in messages:
        if msg.role == "system":
            prompt += f"<|im_start|>system\n{msg.content}<|im_end|>\n"
        elif msg.role == "user":
            prompt += f"<|im_start|>user\n{msg.content}<|im_end|>\n"
        elif msg.role == "assistant":
            prompt += f"<|im_start|>assistant\n{msg.content}<|im_end|>\n"

    prompt += "<|im_start|>assistant\n"
    return prompt


# ========== API 路由 ==========

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "models_loaded": len(get_model_manager().models)
    }


@app.get(f"{API_PREFIX}/models")
async def list_models():
    """列出可用模型（OpenAI 格式）"""
    from config import MODELS_DIR

    manager = get_model_manager()
    models_list = []

    # 扫描本地模型目录
    for model_file in MODELS_DIR.glob("*.gguf"):
        model_id = model_file.stem  # 文件名（不含扩展名）
        is_loaded = model_id in manager.models

        models_list.append({
            "id": model_id,
            "name": model_id,
            "object": "model",
            "loaded": is_loaded,
            "file_size": model_file.stat().st_size
        })

    # 按文件名排序
    models_list.sort(key=lambda x: x["id"])

    return {"object": "list", "data": models_list}


@app.post(f"{API_PREFIX}/chat/completions")
async def chat_completions(req: ChatCompletionRequest):
    """聊天完成（OpenAI 兼容）"""
    manager = get_model_manager()

    try:
        # 加载模型
        engine = manager.load_model(req.model)

        # 构建提示词
        prompt = build_prompt(req.messages, req.model)

        # 生成响应
        if req.stream:
            return StreamingResponse(
                _stream_response(engine, prompt, req),
                media_type="text/event-stream"
            )
        else:
            result = engine.generate(
                prompt,
                max_tokens=req.max_tokens,
                temperature=req.temperature,
                top_p=req.top_p,
                stream=False
            )

            text = result["choices"][0]["text"]

            return ChatCompletionResponse(
                id=f"chatcmpl-{int(datetime.now().timestamp())}",
                created=int(datetime.now().timestamp()),
                model=req.model,
                choices=[{
                    "index": 0,
                    "message": {"role": "assistant", "content": text},
                    "finish_reason": "stop"
                }],
                usage={
                    "prompt_tokens": result["usage"]["prompt_tokens"],
                    "completion_tokens": result["usage"]["completion_tokens"],
                    "total_tokens": result["usage"]["total_tokens"]
                }
            )

    except FileNotFoundError as e:
        logger.error(f"模型未找到: {e}")
        raise HTTPException(status_code=404, detail=f"Model not found: {req.model}")
    except Exception as e:
        logger.error(f"生成失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _stream_response(engine, prompt: str, req: ChatCompletionRequest):
    """流式响应"""
    try:
        result = engine.generate(
            prompt,
            max_tokens=req.max_tokens,
            temperature=req.temperature,
            top_p=req.top_p,
            stream=True
        )

        for chunk in result:
            if "choices" in chunk and len(chunk["choices"]) > 0:
                delta = chunk["choices"][0].get("text", "")
                if delta:
                    yield f"data: {json.dumps({'choices': [{'delta': {'content': delta}}]})}\n\n"

        yield "data: [DONE]\n\n"

    except Exception as e:
        logger.error(f"流式生成失败: {e}")
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


# ========== 管理用 API ==========

@app.get("/admin/models")
async def admin_list_models():
    """管理接口：列出所有加载的模型详情"""
    manager = get_model_manager()
    return {
        "models": manager.list_models(),
        "stats": manager.get_stats()
    }


@app.post("/admin/models/{model_id}/pin")
async def pin_model(model_id: str):
    """固定模型"""
    manager = get_model_manager()
    manager.pin_model(model_id)
    return {"message": f"Model {model_id} pinned"}


@app.post("/admin/models/{model_id}/unpin")
async def unpin_model(model_id: str):
    """取消固定模型"""
    manager = get_model_manager()
    manager.unpin_model(model_id)
    return {"message": f"Model {model_id} unpinned"}


@app.delete("/admin/models/{model_id}")
async def unload_model(model_id: str):
    """卸载模型"""
    manager = get_model_manager()
    manager.unload_model(model_id)
    return {"message": f"Model {model_id} unloaded"}


@app.post("/admin/expire")
async def expire_idle_models():
    """手动触发过期检查"""
    manager = get_model_manager()
    manager.expire_idle_models()
    return {"message": "Idle models expired"}


# ========== 模型下载 API（带实时进度）==========

@app.get("/admin/download/search")
async def search_download_models(query: str = "", source: Optional[str] = None):
    """搜索可下载的模型"""
    from downloader import get_downloader, ModelSource

    downloader = await get_downloader()
    
    source_enum = ModelSource(source) if source else None
    models = await downloader.search_models(query, source_enum)
    return models


@app.get("/admin/download/local")
async def list_local_models():
    """列出本地模型"""
    from downloader import get_downloader

    downloader = await get_downloader()
    models = await downloader.list_local_models()
    return models


@app.post("/admin/download")
async def download_model_stream(request: Request):
    """
    下载模型（Server-Sent Events 流式返回进度）

    响应格式:
    - progress: 0.0-1.0 (下载进度百分比)
    - downloaded: 已下载字节数
    - total: 总字节数
    - speed: 下载速度（字节/秒）
    - done: 是否完成
    - error: 错误信息
    """
    from downloader import get_downloader

    # 先读取请求体（在生成器外部）
    try:
        body = await request.json()
        logger.info(f"请求参数: {body}")
    except Exception as e:
        logger.error(f"解析请求失败: {e}")
        return StreamingResponse(
            iter([f"data: {json.dumps({'error': f'解析请求失败: {str(e)}'})}\n\n"]),
            media_type="text/event-stream"
        )

    source = body.get("source")
    repo_id = body.get("repo_id")
    file_name = body.get("file_name")

    # 验证参数
    if not all([source, repo_id, file_name]):
        return StreamingResponse(
            iter([f"data: {json.dumps({'error': '缺少必要参数'})}\n\n"]),
            media_type="text/event-stream"
        )

    logger.info(f"开始下载: source={source}, repo_id={repo_id}, file_name={file_name}")

    async def event_generator():
        # 先发送连接成功信号
        yield f"data: {json.dumps({'status': 'connected'})}\n\n"
        logger.info("下载流已连接")

        try:
            downloader = await get_downloader()

            # 进度队列（使用异步队列）
            progress_queue = asyncio.Queue()

            # 进度回调（同步函数，使用 put_nowait）
            def progress_callback(progress, downloaded, total, speed):
                progress_queue.put_nowait({
                    "progress": progress,
                    "downloaded": downloaded,
                    "total": total,
                    "speed": speed,
                    "message": f"下载中: {downloaded / (1024*1024):.1f} MB / {total / (1024*1024):.1f} MB"
                })

            # 异步下载任务
            async def download_task():
                try:
                    path = await downloader.download_model(
                        source, repo_id, file_name, progress_callback
                    )
                    await progress_queue.put({"done": True, "path": path})
                except Exception as e:
                    await progress_queue.put({"error": str(e)})

            # 创建下载任务
            download_task_future = asyncio.create_task(download_task())

            # 发送进度事件
            while not download_task_future.done():
                try:
                    progress = await asyncio.wait_for(progress_queue.get(), timeout=0.1)
                    yield f"data: {json.dumps(progress)}\n\n"

                    if progress.get("done") or progress.get("error"):
                        break
                except asyncio.TimeoutError:
                    # 队列为空，继续等待
                    pass

            # 等待下载任务完成
            try:
                await download_task_future
            except Exception as e:
                logger.error(f"下载任务异常: {e}")
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                return

            # 发送剩余的进度消息
            while not progress_queue.empty():
                try:
                    progress = await asyncio.wait_for(progress_queue.get(), timeout=0.1)
                    yield f"data: {json.dumps(progress)}\n\n"
                except asyncio.TimeoutError:
                    break

        except Exception as e:
            logger.error(f"下载流错误: {e}")
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.delete("/admin/download/local")
async def delete_local_model(file_name: str):
    """删除本地模型"""
    from config import MODELS_DIR

    model_path = MODELS_DIR / file_name

    if not model_path.exists():
        raise HTTPException(status_code=404, detail=f"模型文件不存在: {file_name}")

    # 检查是否已加载
    manager = get_model_manager()
    model_id = model_path.stem
    if model_id in manager.models:
        # 先卸载模型
        manager.unload_model(model_id)
        logger.info(f"已卸载模型: {model_id}")

    # 删除文件
    model_path.unlink()
    logger.info(f"已删除模型文件: {model_path}")

    return {"message": f"模型 {file_name} 已删除"}


if __name__ == "__main__":
    import uvicorn
    from config import API_HOST, API_PORT

    uvicorn.run(app, host=API_HOST, port=API_PORT)
