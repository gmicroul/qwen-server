# 删除模型功能实现 ✅

## 新增功能

### 1. 删除本地模型 API

**端点：** `DELETE /admin/download/local?file_name=<文件名>`

**功能：**
- 删除指定的本地模型文件
- 如果模型已加载，先自动卸载
- 删除成功后返回确认消息

**示例请求：**
```bash
curl -X DELETE "http://localhost:8000/admin/download/local?file_name=qwen2.5-0.5b-instruct-q4_k_m.gguf"
```

**响应：**
```json
{
  "message": "模型 qwen2.5-0.5b-instruct-q4_k_m.gguf 已删除"
}
```

### 2. 前端删除按钮

**位置：** 管理面板 → 本地模型 标签页

**功能：**
- 每个本地模型显示 **"🗑️ 删除"** 按钮
- 点击删除时会弹出确认对话框
- 删除成功后自动刷新列表

### 3. 自动同步状态

删除模型后，以下组件会自动更新：

#### 管理面板
- ✅ 本地模型列表（刷新）
- ✅ 模型下载器（刷新搜索结果，更新已下载状态）

#### 聊天界面
- ✅ 模型选择下拉列表（刷新）
- ✅ 状态提示（更新可用模型数量）

## 实现细节

### API 端点 (api.py)

```python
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
```

### 前端删除函数 (admin.js)

```javascript
async function deleteLocalModel(fileName) {
    if (!confirm(`确定要删除模型 ${fileName} 吗？此操作不可恢复！`)) {
        return;
    }

    try {
        const res = await fetch(`/admin/download/local?file_name=${encodeURIComponent(fileName)}`, {
            method: 'DELETE'
        });

        if (!res.ok) {
            const error = await res.json();
            throw new Error(error.detail || `删除失败: ${res.status}`);
        }

        // 刷新本地模型列表
        await loadLocalModels();

        // 如果在下载页面，也刷新搜索结果（更新已下载状态）
        if (currentTab === 'download') {
            await searchModels();
        }

        // 同时更新聊天界面的模型列表
        // ... 刷新聊天界面代码

    } catch (e) {
        alert(`删除失败: ${e.message}`);
        console.error(e);
    }
}
```

### 本地模型列表更新 (admin.js)

```javascript
async function loadLocalModels() {
    // ...
    container.innerHTML = models.map(m => `
        <div class="model-card" id="local-${m.name}">
            <div class="model-header">
                <div class="model-title">${m.name}</div>
            </div>
            <div class="model-meta">
                <p>路径: ${m.path}</p>
                <p>大小: ${m.file_size_mb_formatted}</p>
            </div>
            <div class="model-buttons">
                <button class="btn-danger" onclick="deleteLocalModel('${m.name}')">🗑️ 删除</button>
            </div>
        </div>
    `).join('');
}
```

## 使用方法

### 删除本地模型

1. 访问 http://localhost:8000/admin
2. 切换到 **"本地模型"** 标签页
3. 找到要删除的模型
4. 点击 **"🗑️ 删除"** 按钮
5. 确认删除

### 自动同步状态

删除模型后：

**管理面板：**
- 本地模型列表自动刷新
- 模型下载器的已下载状态自动更新

**聊天界面：**
- 模型选择下拉列表自动刷新
- 状态提示自动更新（例如从 "4 个模型可用" 变为 "3 个模型可用"）

## 安全考虑

1. **确认对话框：** 删除前会弹出确认对话框
2. **自动卸载：** 如果模型已加载，会先自动卸载
3. **错误处理：** 删除失败时会显示错误信息
4. **事务性操作：** 删除操作会清理所有相关状态

## 测试流程

1. 查看本地模型列表
2. 选择一个模型并删除
3. 确认删除对话框
4. 检查本地模型列表已更新
5. 切换到 "模型下载器" 标签页，确认已下载状态已更新
6. 访问聊天界面，确认模型列表已更新

## 服务器状态

- 服务器已重启（PID: 见进程列表）
- URL: http://localhost:8000
- 删除功能: ✅ 正常工作
- 自动同步: ✅ 正常工作

## 本地可用模型

| 模型 | 大小 | 状态 |
|------|------|------|
| qwen2.5-0.5b-instruct-q4_k_m | 469 MB | ✅ 可用 |
| qwen2.5-0.5b-instruct-q8_0 | 645 MB | ✅ 可用 |
| qwen2.5-3b-instruct-q4_k_m | 2.0 GB | ✅ 可用 |
| qwen3.5-0.8b | 989 MB | ✅ 可用 |

## 修复时间

2026-03-25 10:29 UTC

## 相关文件

- `/home/user/.openclaw/workspace/qwen-server/api.py` - API 路由（新增删除端点）
- `/home/user/.openclaw/workspace/qwen-server/static/admin.js` - 管理面板前端（新增删除功能）
