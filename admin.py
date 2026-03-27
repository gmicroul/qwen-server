"""
Web 管理面板路由
"""

import logging
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

logger = logging.getLogger(__name__)

# 创建路由器
admin_router = APIRouter(prefix="/admin", include_in_schema=False)

# 模板引擎
templates = Jinja2Templates(directory="templates")


@admin_router.get("/", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    """管理面板首页"""
    # TODO: 实现管理面板
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Qwen Server Admin</title>
        <meta charset="utf-8">
        <style>
            body { font-family: -apple-system, sans-serif; margin: 40px; }
            h1 { color: #333; }
            .status { background: #f0f0f0; padding: 20px; border-radius: 8px; }
            .models { margin-top: 20px; }
            .model { background: white; padding: 15px; margin: 10px 0; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
            .loaded { border-left: 4px solid #4caf50; }
            .pinned { border-left: 4px solid #2196f3; }
            button { padding: 8px 16px; margin: 0 5px; border: none; border-radius: 4px; cursor: pointer; }
            .btn-pin { background: #2196f3; color: white; }
            .btn-unpin { background: #ff9800; color: white; }
            .btn-unload { background: #f44336; color: white; }
        </style>
    </head>
    <body>
        <h1>🚀 Qwen Server 管理面板</h1>

        <div class="status" id="status">
            <p>加载中...</p>
        </div>

        <div class="models" id="models">
            <h2>已加载模型</h2>
            <div id="models-list"></div>
        </div>

        <div style="margin-top: 30px;">
            <h2>操作</h2>
            <button onclick="loadModels()">🔄 刷新</button>
            <button onclick="expireIdle()">🧹 清理空闲</button>
        </div>

        <script>
            async function loadModels() {
                const res = await fetch('/admin/models');
                const data = await res.json();

                // 更新状态
                const stats = data.stats;
                document.getElementById('status').innerHTML = `
                    <h3>状态</h3>
                    <p>已加载: ${stats.loaded_models} / ${stats.max_loaded_models}</p>
                    <p>已固定: ${stats.pinned_models}</p>
                    <p>总请求: ${stats.total_requests}</p>
                    <p>总生成: ${stats.total_tokens} tokens</p>
                `;

                // 更新模型列表
                const modelsList = document.getElementById('models-list');
                if (data.models.length === 0) {
                    modelsList.innerHTML = '<p>没有加载的模型</p>';
                } else {
                    modelsList.innerHTML = data.models.map(m => `
                        <div class="model ${m.loaded ? 'loaded' : ''} ${m.is_pinned ? 'pinned' : ''}">
                            <h3>${m.model_id}</h3>
                            <p>路径: ${m.model_path}</p>
                            <p>已加载: ${m.loaded ? '✅' : '❌'}</p>
                            <p>已固定: ${m.is_pinned ? '📌' : '❌'}</p>
                            <p>请求数: ${m.memory?.request_count || 0}</p>
                            <p>生成 tokens: ${m.memory?.total_generation_tokens || 0}</p>
                            ${m.loaded ? `
                                <p>内存: ${m.memory?.rss_mb?.toFixed(1) || 0} MB</p>
                                <p>加载时间: ${m.memory?.loaded_at || '-'}</p>
                                <p>最后使用: ${m.memory?.last_used_at || '-'}</p>
                                ${m.is_pinned
                                    ? `<button class="btn-unpin" onclick="unpin('${m.model_id}')">📌 取消固定</button>`
                                    : `<button class="btn-pin" onclick="pin('${m.model_id}')">🔒 固定</button>`
                                }
                                <button class="btn-unload" onclick="unload('${m.model_id}')">🗑️ 卸载</button>
                            ` : ''}
                        </div>
                    `).join('');
                }
            }

            async function pin(modelId) {
                await fetch(`/admin/models/${modelId}/pin`, { method: 'POST' });
                loadModels();
            }

            async function unpin(modelId) {
                await fetch(`/admin/models/${modelId}/unpin`, { method: 'POST' });
                loadModels();
            }

            async function unload(modelId) {
                if (confirm(`确定要卸载模型 ${modelId} 吗？`)) {
                    await fetch(`/admin/models/${modelId}`, { method: 'DELETE' });
                    loadModels();
                }
            }

            async function expireIdle() {
                await fetch('/admin/expire', { method: 'POST' });
                loadModels();
            }

            // 初始加载
            loadModels();

            // 每30秒自动刷新
            setInterval(loadModels, 30000);
        </script>
    </body>
    </html>
    """
