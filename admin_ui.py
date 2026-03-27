"""
Web 管理面板 - 包含模型下载器
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/admin", include_in_schema=False)


@router.get("/", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    """管理面板首页（包含模型下载器）"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Qwen Server Admin</title>
        <meta charset="utf-8">
        <style>
            * { box-sizing: border-box; }
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
            .container { max-width: 1200px; margin: 0 auto; }
            h1 { color: #333; margin-bottom: 20px; }
            .card { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
            .card h2 { margin-top: 0; color: #555; border-bottom: 2px solid #f0f0f0; padding-bottom: 10px; }
            .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }
            .stat-item { background: #f9f9f9; padding: 15px; border-radius: 6px; text-align: center; }
            .stat-value { font-size: 24px; font-weight: bold; color: #2196f3; }
            .stat-label { font-size: 14px; color: #666; margin-top: 5px; }

            /* 模型列表 */
            .model-list { display: grid; gap: 15px; }
            .model-card { background: white; padding: 15px; border-radius: 6px; border-left: 4px solid #4caf50; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
            .model-card.loaded { border-left-color: #4caf50; }
            .model-card.pinned { border-left-color: #2196f3; }
            .model-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
            .model-title { font-weight: bold; font-size: 16px; }
            .model-meta { font-size: 13px; color: #666; }
            .model-buttons { display: flex; gap: 8px; margin-top: 10px; }

            /* 按钮 */
            button { padding: 8px 16px; margin: 0 5px; border: none; border-radius: 4px; cursor: pointer; font-size: 14px; transition: background 0.2s; }
            button:hover { opacity: 0.9; }
            .btn-primary { background: #2196f3; color: white; }
            .btn-success { background: #4caf50; color: white; }
            .btn-warning { background: #ff9800; color: white; }
            .btn-danger { background: #f44336; color: white; }
            button:disabled { background: #ccc; cursor: not-allowed; }

            /* 模型下载器 */
            .downloader { margin-top: 20px; }
            .search-box { display: flex; gap: 10px; margin-bottom: 15px; }
            .search-box input { flex: 1; padding: 10px; border: 1px solid #ddd; border-radius: 4px; }
            .search-box select { padding: 10px; border: 1px solid #ddd; border-radius: 4px; }

            .models-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 15px; }
            .download-card { background: white; border: 1px solid #ddd; border-radius: 6px; padding: 15px; }
            .download-card .source-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
            .download-card .source-huggingface { background: #ffeb3b; color: #333; }
            .download-card .source-huggingface-mirror { background: #4caf50; color: white; }
            .download-card .source-modelscope { background: #e91e63; color: white; }
            .download-card .file-size { font-size: 14px; color: #666; margin-top: 8px; }
            .progress-bar { height: 8px; background: #f0f0f0; border-radius: 4px; overflow: hidden; margin-top: 10px; display: none; }
            .progress-inner { height: 100%; background: #4caf50; transition: width 0.3s; }
            .download-status { font-size: 13px; color: #666; margin-top: 8px; }

            /* Tabs */
            .tabs { display: flex; border-bottom: 2px solid #f0f0f0; margin-bottom: 15px; }
            .tab { padding: 10px 20px; cursor: pointer; border-bottom: none; background: none; font-size: 14px; }
            .tab.active { border-bottom: 3px solid #2196f3; color: #2196f3; font-weight: bold; }
            .tab-content { display: none; }
            .tab-content.active { display: block; }

            /* Loading */
            .loading { text-align: center; padding: 20px; color: #666; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🚀 Qwen Server 管理面板</h1>

            <div class="tabs">
                <button class="tab active" onclick="switchTab('status')">状态</button>
                <button class="tab" onclick="switchTab('models')">已加载模型</button>
                <button class="tab" onclick="switchTab('download')">模型下载器</button>
                <button class="tab" onclick="switchTab('local')">本地模型</button>
            </div>

            <!-- 状态页 -->
            <div id="tab-status" class="tab-content active">
                <div class="card">
                    <h2>系统状态</h2>
                    <div class="stats-grid" id="stats">
                        <div class="loading">加载中...</div>
                    </div>
                </div>
            </div>

            <!-- 已加载模型 -->
            <div id="tab-models" class="tab-content">
                <div style="margin-bottom: 15px;">
                    <button onclick="loadModels()" class="btn-primary">🔄 刷新</button>
                    <button onclick="expireIdle()" class="btn-success">🧹 清理空闲模型</button>
                </div>
                <div id="models-list" class="model-list"></div>
            </div>

            <!-- 模型下载器 -->
            <div id="tab-download" class="tab-content">
                <div class="card downloader">
                    <h2>模型下载器 📥</h2>

                    <div class="search-box">
                        <input type="text" id="search-query" placeholder="搜索模型（支持关键词）">
                        <select id="source-filter">
                            <option value="">全部来源</option>
                            <option value="huggingface">HuggingFace</option>
                            <option value="huggingface-mirror">🌐 HF镜像（推荐）</option>
                            <option value="modelscope">魔塔社区（ModelScope）</option>
                        </select>
                        <button onclick="searchModels()" class="btn-primary">🔍 搜索</button>
                    </div>

                    <div id="download-results" class="models-grid"></div>
                </div>
            </div>

            <!-- 本地模型 -->
            <div id="tab-local" class="tab-content">
                <div style="margin-bottom: 15px;">
                    <button onclick="loadLocalModels()" class="btn-primary">🔄 刷新</button>
                </div>
                <div id="local-models-list" class="model-list"></div>
            </div>
        </div>

        <script src="/static/admin.js"></script>
    </body>
    </html>
    """
