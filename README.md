# Qwen Server - 首发版本 v1.0

## 项目概述

**项目名称：** Qwen Server
**版本：** v1.0 (首发)
**发布日期：** 2026-03-25
**状态：** ✅ 可用

**项目目标：** 本地运行 Qwen 大语言模型，提供 OpenAI 兼容 API 和 Web 界面

## 功能特性

### 核心功能
- ✅ 模型加载和管理
- ✅ OpenAI 兼容 API (`/v1/models`, `/v1/chat/completions`)
- ✅ 聊天界面（支持移动端和桌面端）
- ✅ 管理后台
- ✅ 模型下载器（支持 HF、HF-Mirror、ModelScope）
- ✅ 模型删除功能

### 模型支持
- ✅ GGUF 格式（量化模型）
- ✅ Qwen2.5 / Qwen3.5 系列
- ✅ 自动加载/卸载
- ✅ 固定热门模型

### API 功能
- ✅ Server-Sent Events (流式响应)
- ✅ 温度、Max Tokens 参数调整
- ✅ 系统提示词支持
- ✅ 对话历史保存

## 技术栈

### 后端
- **语言：** Python 3.13
- **框架：** FastAPI
- **模型运行时：** llama-cpp-python
- **模型量化：** GGUF

### 前端
- **纯 HTML/CSS/JavaScript**
- **无任何前端框架依赖**
- **移动端响应式设计**

## 服务器配置

### 系统环境
- **操作系统：** Linux
- **架构：** ARM64 (一加6T)
- **内存：** 6GB
- **可用内存限制：** 5GB

### 模型配置
```python
N_CTX = 4096              # 上下文长度
N_THREADS = 4             # 线程数（ARM64 优化）
MAX_LOADED_MODELS = 2     # 最大加载模型数
MODEL_TTL_SECONDS = 600   # 模型 TTL（10分钟）
```

### API 配置
```python
API_HOST = "0.0.0.0"
API_PORT = 8000
API_PREFIX = "/v1"
```

## 项目结构

```
qwen-server/
├── main.py                 # 服务器入口
├── api.py                  # API 路由
├── model_manager.py        # 模型管理
├── chat_ui.py               # 聊天界面 HTML
├── admin_ui.py              # 管理后台 HTML
├── downloader.py           # 模型下载器
├── config.py                # 配置管理
├── models/                  # 模型文件目录
├── cache/                   # 缓存目录
│   └── kv_cache/           # KV Cache
├── logs/                    # 日志目录
├── static/                  # 静态资源
│   ├── chat.min.js         # 聊天界面 JS（精简版）
│   ├── admin.js            # 管理后台 JS
│   └── ...
├── venv/                    # Python 虚拟环境
└── README.md                # 项目说明

文档：
├── DOWNLOAD_FIX_FINAL.md          # 下载功能修复文档
├── CHAT_FIX.md                   # 聊天界面修复文档
├── DELETE_MODEL_FIX.md           # 删除模型功能文档
├── CHAT_ADMIN_FIX.md             # 管理面板修复文档
├── CHAT_STREAM_FINAL_FIX.md       # 流式响应修复文档
├── CHAT_MOBILE_WORKING.md         # 移动端可用方案文档
└── CHAT_MOBILE_STREAMING.md       # 移动端流式方案文档
```

## 安装和使用

### 安装依赖
```bash
cd qwen-server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 启动服务器
```bash
nohup ./venv/bin/python main.py > logs/server.log 2>&1 &
```

### 访问地址
- **聊天界面：** http://localhost:8000/
- **管理后台：** http://localhost:8000/admin
- **API 端点：** http://localhost:8000/v1
- **健康检查：** http://localhost:8000/health

## API 使用

### 获取模型列表
```bash
curl http://localhost:8000/v1/models
```

### 聊天完成（OpenAI 兼容）
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen2.5-0.5b-instruct-q4_k_m",
    "messages": [{"role": "user", "content": "你好"}],
    "temperature": 0.7,
    "max_tokens": 512,
    "stream": false
  }'
```

### 流式响应
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen2.5-0.5b-instruct-q4_k_m",
    "messages": [{"role": "user", "content": "你好"}],
    "stream": true
  }'
```

## 关键问题和解决方案

### 1. 模型下载功能 ✅

**问题：**
- 异步队列死锁（同步 Queue 在异步环境中）
- 请求体读取卡死（在流式响应中读取）
- 前端错误处理缺失

**解决方案：**
- 改用 `asyncio.Queue` 异步队列
- 将请求体读取移到生成器外部
- 完善前端错误处理

### 2. 聊天界面消息显示 ✅

**问题：**
- 流式响应无法实时更新
- 移动端 DOM 更新后浏览器不渲染
- 消息宽度异常（只有 55px）

**解决方案：**
- 移动端：一次性显示（收集所有流式数据后显示）
- 桌面端：批量更新（每 100ms 更新一次）
- 移除 `min-width: 600px`，使用 `width: 100%`
- 添加移动端响应式 CSS

### 3. 最终方案：两端一次性显示 ✅

**问题：**
- 桌面端流式更新也有显示问题
- typing 指示器遮挡消息

**最终解决方案：**
- 两端都使用最简单可靠的方法：一次性显示
- 移除 typing 指示器
- 按钮状态反馈（"正在输入..."）

**原因：**
- 移动端浏览器对频繁 DOM 更新有严格限制
- 为了保证可用性，牺牲了流式打字效果
- 对于生产环境，稳定性 > 体验

## 性能优化

### ARM64 优化
- 线程数设置为 4（ARM64 最优）
- 使用 F16 KV Cache
- 启用 MMAP

### 内存管理
- 最大加载 2 个模型
- 模型 TTL：10 分钟
- 内存限制：5GB

### 模型支持
- 推荐 0.5B-3B 量化模型
- 支持 Q4_K_M、Q8_0 等量化级别
- 支持 Qwen2.5 和 Qwen3.5 系列

## 已测试设备

### 移动端
- ✅ 一加6T (1080x2340, 竖屏)
- ✅ 消息正常显示
- ✅ 无横向滚动条
- ✅ 响应式布局正常

### 桌面端
- ✅ Linux 桌面
- ✅ API 正常工作
- ✅ 聊天界面正常

## 已下载的模型

| 模型 | 量化级别 | 大小 | 状态 |
|------|---------|------|------|
| qwen2.5-0.5b-instruct-q4_k_m | Q4_K_M | 469 MB | ✅ 可用 |
| qwen2.5-0.5b-instruct-q8_0 | Q8_0 | 645 MB | ✅ 可用 |
| qwen2.5-3b-instruct-q4_k_m | Q4_K_M | 2.0 GB | ✅ 可用 |
| qwen3.5-0.8b | - | 989 MB | ✅ 可用 |

## 已知限制

1. **没有流式打字效果**
   - 原因：移动端浏览器限制
   - 影响：用户体验略差
   - 状态：接受（稳定性优先）

2. **内存限制**
   - 最大 5GB
   - 限制了大模型加载

3. **单用户**
   - 不支持多租户
   - 需要手动管理模型

## 后续改进方向

### 短期
- [ ] 添加用户认证
- [ ] 改进流式显示（研究更高效的方法）
- [ ] 添加语音输入/输出

### 长期
- [ ] 多租户支持
- [ ] 分布式部署
- [ ] RAG（检索增强生成）
- [ ] 插件系统

## 依赖项

```
fastapi
uvicorn
llama-cpp-python
httpx
aiofiles
psutil
pydantic
```

## 启动脚本

```bash
#!/bin/bash
cd /home/user/.openclaw/workspace/qwen-server
source venv/bin/activate
nohup ./venv/bin/python main.py > logs/server.log 2>&1 &
echo "Qwen Server 已启动: http://localhost:8000"
```

## 停止脚本

```bash
#!/bin/bash
pkill -f "python.*qwen-server.*main.py"
echo "Qwen Server 已停止"
```

## 日志

- 服务器日志：`logs/server.log`
- 查看实时日志：`tail -f logs/server.log`

## 项目地址

- **本地路径：** `/home/user/.openclaw/workspace/qwen-server`
- **访问地址：** http://localhost:8000

## 技术债务

1. **流式显示问题**
   - 当前使用一次性显示
   - 需要研究更好的方式

2. **代码重复**
   - API 代码可以重构
   - 前端代码可以模块化

3. **测试覆盖**
   - 没有自动化测试
   - 需要添加单元测试和集成测试

## 总结

**首发版本 v1.0 是一个可用的、功能完整的本地 AI 服务。**

虽然牺牲了流式显示的打字效果，但保证了在移动端和桌面端的稳定性。对于个人使用和小团队场景，这个版本已经足够强大。

---

**版本：** v1.0 (首发)
**发布日期：** 2026-03-25
**作者：** 玖伍贰柒
**状态：** ✅ 可用
