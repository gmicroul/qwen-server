// 管理面板 JavaScript - 带实时下载进度

let currentTab = 'status';
const downloads = new Map(); // 追踪下载状态

// 切换 Tab
function switchTab(tabName) {
    document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
    event.target.classList.add('active');

    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    document.getElementById(`tab-${tabName}`).classList.add('active');

    if (tabName === 'status') loadStats();
    if (tabName === 'models') loadModels();
    if (tabName === 'download') {
        searchModels();
        // 恢复下载进度
        recoverDownloads();
    }
    if (tabName === 'local') loadLocalModels();
}

// ========== 状态 ==========

async function loadStats() {
    const container = document.getElementById('stats');
    try {
        const res = await fetch('/admin/models');
        const data = await res.json();
        const stats = data.stats;

        container.innerHTML = `
            <div class="stat-item">
                <div class="stat-value">${stats.loaded_models} / ${stats.max_loaded_models}</div>
                <div class="stat-label">已加载模型</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${stats.pinned_models}</div>
                <div class="stat-label">已固定模型</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${stats.total_requests}</div>
                <div class="stat-label">总请求数</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${stats.total_tokens}</div>
                <div class="stat-label">总生成 tokens</div>
            </div>
        `;
    } catch (e) {
        container.innerHTML = `<div class="loading">加载失败: ${e.message}</div>`;
    }
}

// ========== 已加载模型 ==========

async function loadModels() {
    const container = document.getElementById('models-list');
    container.innerHTML = '<div class="loading">加载中...</div>';

    try {
        const res = await fetch('/admin/models');
        const data = await res.json();

        if (data.models.length === 0) {
            container.innerHTML = '<p>没有加载的模型</p>';
            return;
        }

        container.innerHTML = data.models.map(m => `
            <div class="model-card ${m.memory?.is_pinned ? 'pinned' : ''}">
                <div class="model-header">
                    <div class="model-title">${m.model_id}</div>
                    ${m.memory?.is_pinned ? '<span style="color: #2196f3;">📌 已固定</span>' : ''}
                </div>
                <div class="model-meta">
                    <p>路径: ${m.model_path}</p>
                    <p>内存: ${m.memory?.rss_mb ? m.memory.rss_mb?.toFixed(1) + ' MB' : 'N/A'}</p>
                    <p>请求数: ${m.memory?.request_count || 0}</p>
                    <p>生成 tokens: ${m.memory?.total_generation_tokens || 0}</p>
                </div>
                <div class="model-buttons">
                    ${m.is_pinned
                        ? `<button class="btn-warning" onclick="unpin('${m.model_id}')">📌 取消固定</button>`
                        : `<button class="btn-primary" onclick="pin('${m.model_id}')">🔒 固定</button>`
                    }
                    <button class="btn-danger" onclick="unload('${m.model_id}')">🗑️ 卸载</button>
                </div>
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = `<p>加载失败: ${e.message}</p>`;
    }
}

// ========== 模型下载器（带实时进度）==========

// 存储已下载的模型文件名
let downloadedModels = new Set();

async function searchModels() {
    const query = document.getElementById('search-query').value;
    const source = document.getElementById('source-filter').value;

    const container = document.getElementById('download-results');
    container.innerHTML = '<div class="loading">搜索中...</div>';

    try {
        // 先获取已下载的模型列表
        const localRes = await fetch('/admin/download/local');
        const localModels = await localRes.json();
        downloadedModels = new Set(localModels.map(m => m.name));

        const params = new URLSearchParams();
        if (query) params.set('query', query);
        if (source) params.set('source', source);

        const res = await fetch(`/admin/download/search?${params}`);
        const models = await res.json();

        if (models.length === 0) {
            container.innerHTML = '<p>未找到模型</p>';
            return;
        }

        container.innerHTML = models.map(m => {
            const downloadKey = `${m.source}/${m.repo_id}`;
            const isDownloading = downloads.has(downloadKey);
            const isDownloaded = downloadedModels.has(m.file_name);

            return `
            <div class="download-card" id="card-${downloadKey.replace(/\//g, '-')}">
                <div>
                    <span class="source-badge source-${m.source}">
                        ${m.source === 'huggingface' ? '🤗 HuggingFace' :
                          m.source === 'huggingface-mirror' ? '🌐 HF镜像' :
                          m.source === 'modelscope' ? '🧙 魔塔社区' : m.source}
                    </span>
                    <strong style="margin-left: 10px;">${m.name}</strong>
                    ${isDownloaded ? '<span style="color: #4caf50; margin-left: 10px;">✅ 已下载</span>' : ''}
                </div>
                <p style="margin-top: 8px; font-size: 14px; color: #666;">${m.description || '无描述'}</p>
                <div class="file-size">大小: ${m.file_size_mb_formatted}</div>
                <div class="file-size">文件: ${m.file_name}</div>

                <div class="progress-bar" id="progress-${downloadKey.replace(/\//g, '-')}">
                    <div class="progress-inner" style="width: 0%"></div>
                </div>

                <div class="download-status" id="status-${downloadKey.replace(/\//g, '-')}">
                    ${isDownloading ? '下载中...' : ''}
                </div>

                <div class="model-buttons">
                    ${isDownloaded ? `
                        <button class="btn-primary" disabled>✅ 已下载</button>
                    ` : isDownloading ? `
                        <button class="btn-danger"
                                onclick="cancelDownload('${downloadKey}')"
                                id="btn-${downloadKey.replace(/\//g, '-')}">
                            ❌ 取消下载
                        </button>
                    ` : `
                        <button class="btn-success"
                                onclick="downloadModel('${m.source}', '${m.repo_id}', '${m.file_name}', ${m.file_size})"
                                id="btn-${downloadKey.replace(/\//g, '-')}">
                            📥 下载
                        </button>
                    `}
                </div>
            </div>
        `}).join('');

        // 恢复下载进度
        recoverDownloads();
    } catch (e) {
        container.innerHTML = `<p>搜索失败: ${e.message}</p>`;
    }
}

// 取消下载
function cancelDownload(downloadKey) {
    const safeKey = downloadKey.replace(/\//g, '-');
    const button = document.getElementById(`btn-${safeKey}`);
    const statusDiv = document.getElementById(`status-${safeKey}`);

    if (confirm('确定要取消下载吗？已下载的部分将被删除。')) {
        // 取消下载（通过刷新页面来中断）
        if (button) {
            button.textContent = '⏳ 取消中...';
            button.disabled = true;
        }
        if (statusDiv) statusDiv.textContent = '正在取消下载...';

        // 刷新页面来中断下载
        setTimeout(() => {
            location.reload();
        }, 1000);
    }
}

async function downloadModel(source, repoId, fileName, fileSize) {
    const downloadKey = `${source}/${repoId}`;
    const safeKey = downloadKey.replace(/\//g, '-');

    const button = document.getElementById(`btn-${safeKey}`);
    const progressBar = document.getElementById(`progress-${safeKey}`);
    const progressInner = progressBar ? progressBar.querySelector('.progress-inner') : null;
    const statusDiv = document.getElementById(`status-${safeKey}`);

    // 改为取消下载按钮
    if (button) {
        button.textContent = '❌ 取消下载';
        button.className = 'btn-danger';
        button.onclick = () => cancelDownload(downloadKey);
    }

    // 显示进度条
    if (progressBar) progressBar.style.display = 'block';

    // 记录下载开始
    downloads.set(downloadKey, {
        startTime: Date.now(),
        downloaded: 0,
        total: fileSize
    });

    try {
        const res = await fetch('/admin/download', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ source, repo_id: repoId, file_name: fileName })
        });

        if (!res.ok) {
            throw new Error(`HTTP ${res.status}: ${res.statusText}`);
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let lastSpeedUpdate = 0;

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));

                        if (data.progress !== undefined && progressInner) {
                            const percent = Math.round(data.progress * 100);
                            progressInner.style.width = `${percent}%`;
                        }

                        if (data.downloaded && data.total) {
                            const percent = Math.round(data.downloaded / data.total * 100);
                            const downloadedMB = (data.downloaded / (1024*1024)).toFixed(1);
                            const totalMB = (data.total / (1024*1024)).toFixed(1);

                            // 计算速度
                            if (data.speed && data.speed > 0) {
                                const speedMB = data.speed / (1024*1024);
                                const timeLeft = (data.total - data.downloaded) / data.speed;
                                const timeLeftMin = Math.round(timeLeft / 60);

                                if (statusDiv) {
                                    statusDiv.innerHTML = `
                                        下载中: ${downloadedMB} MB / ${totalMB} MB (${percent}%)<br>
                                        速度: ${speedMB.toFixed(1)} MB/s<br>
                                        剩时间: ${timeLeftMin} 分钟
                                    `;
                                }
                            } else {
                                if (statusDiv) {
                                    statusDiv.textContent = `下载中: ${downloadedMB} MB / ${totalMB} MB (${percent}%)`;
                                }
                            }
                        }

                        if (data.done) {
                            if (button) {
                                button.textContent = '✅ 完成';
                                button.disabled = true;
                            }
                            if (statusDiv) statusDiv.textContent = '下载完成！';

                            downloads.delete(downloadKey);

                            // 3秒后刷新本地模型列表
                            setTimeout(() => {
                                if (currentTab === 'local') loadLocalModels();
                            }, 3000);

                            if (button) setTimeout(() => {
                                button.textContent = '已下载';
                            }, 3000);
                        }

                        if (data.error) {
                            throw new Error(data.error);
                        }
                    } catch (e) {
                        // 忽略 JSON 解析错误（可能是不完整的 chunk）
                        console.error('解析错误:', e);
                    }
                }
            }

            // 每1000ms更新一次速度显示（避免过于频繁）
            const now = Date.now();
            if (now - lastSpeedUpdate > 1000) {
                lastSpeedUpdate = now;
            }
        }
    } catch (e) {
        if (statusDiv) statusDiv.textContent = `下载失败: ${e.message}`;
        if (button) {
            button.textContent = '❌ 失败';
            button.disabled = false;
        }
        downloads.delete(downloadKey);
        console.error('下载错误:', e);
    }
}

// 恢复下载进度
function recoverDownloads() {
    downloads.forEach((info, key) => {
        const safeKey = key.replace(/\//g, '-');
        const button = document.getElementById(`btn-${safeKey}`);
        if (button) {
            button.disabled = true;
            button.textContent = '⏳ 下载中...';
        }
    });
}

// ========== 本地模型 ==========

async function loadLocalModels() {
    const container = document.getElementById('local-models-list');
    container.innerHTML = '<div class="loading">加载中...</div>';

    try {
        const res = await fetch('/admin/download/local');
        const models = await res.json();

        if (models.length === 0) {
            container.innerHTML = '<p>没有本地模型</p>';
            return;
        }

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
    } catch (e) {
        container.innerHTML = `<p>加载失败: ${e.message}</p>`;
    }
}

// 删除本地模型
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
        try {
            const chatRes = await fetch('/v1/models');
            await chatRes.json();
        } catch (e) {
            console.error('刷新聊天模型列表失败:', e);
        }

        // 刷新后的模型选择器会自动更新
        const chatModels = document.getElementById('model-select');
        if (chatModels) {
            // 重新加载模型列表
            const modelRes = await fetch('/v1/models');
            const modelData = await modelRes.json();
            chatModels.innerHTML = modelData.data.map(m =>
                `<option value="${m.id}">${m.id} ${m.loaded ? '✅' : ''}</option>`
            ).join('');

            const availableModelsDiv = document.getElementById('status');
            if (availableModelsDiv) {
                const loadedCount = modelData.data.filter(m => m.loaded).length;
                availableModelsDiv.textContent = `${modelData.data.length} 个模型可用 (${loadedCount} 个已加载)`;
            }
        }

    } catch (e) {
        alert(`删除失败: ${e.message}`);
        console.error(e);
    }
}

// ========== 模型操作 ==========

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

// ========== 初始化 ==========

document.addEventListener('DOMContentLoaded', () => {
    loadStats();

    // 自动刷新状态
    setInterval(() => {
        if (currentTab === 'status') loadStats();
    }, 30000);
});
