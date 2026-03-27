# HF-Mirror 下载测试结果

## 测试发现

经过详细测试，发现 **HF-Mirror 也有问题**：

### 问题现象

1. **URL 返回 302 重定向** - 需要跟随重定向
2. **下载进度无法显示** - 即使跟随了重定向，流式读取失败
3. **客户端超时** - httpx 在处理流式响应时可能会遇到连接问题

### 测试结果

| 源 | HEAD 请求 | GET 请求 | 流式下载 |
|----|---------|---------|---------|
| **HF-Mirror** | ✅ 302 → 200 | ✅ 200 OK | ❌ 失败 |
| **HuggingFace 官方** | ❌ 超时 | ❌ 无法访问 | ❌ 不可用 |
| **ModelScope** | ✅ 200 OK | ✅ 返回 HTML | ❌ 不是文件 |

---

## 🔍 根本原因

### HuggingFace 和 HF-Mirror 的问题

1. **可能需要认证** - 新的 HuggingFace API 可能需要 API Token
2. **反爬虫机制** - 可能检测到自动化请求并拒绝
3. **流式下载限制** - 大文件流式下载可能需要特殊的客户端设置

### ModelScope 的问题

1. **API 格式不正确** - 返回 HTML 页面而不是二进制文件
2. **需要 SDK** - 官方建议使用 modelscope Python 包

---

## 💡 建议解决方案

### 方案 1：使用模型文件直接下载

如果 HuggingFace/Mirror 无法通过 API 下载，可以考虑：

1. **手动下载** - 在电脑上先手动下载 GGUF 文件
2. **传输到设备** - 通过数据线或网络传输
3. **复制到 models 目录** - `/home/user/.openclaw/workspace/qwen-server/models/`

### 方案 2：使用其他方法

1. **使用 wget/curl** - 直接命令行下载
2. **使用 git-lfs** - 如果模型仓库支持
3. **使用 aria2** - 支持多线程下载

### 方案 3：寻找其他镜像站

搜索其他的 HuggingFace 镜像：
- `hf-mirror.com` - 已测试（有问题）
- `hf.co.cn` - 可能存在
- 其他社区镜像

---

## ⚠️ 当前状态

| 下载源 | 状态 | 说明 |
|---------|------|------|
| HuggingFace 官方 | ❌ 不可访问 | 被墙 |
| HF-Mirror | ❌ 流式下载失败 | 302 重定向 |
| ModelScope | ❌ API 问题 | 返回 HTML |

---

## 🎯 建议

由于所有公开的下载源都无法正常工作，建议：

### 短期：手动下载模型文件

如果你在其他设备上能访问 HuggingFace：
1. 手动下载 GGUF 文件
2. 通过数据线/网络传输到一加6T
3. 复制到 `/home/user/.openclaw/workspace/qwen-server/models/`

### 长期：寻找可用的下载渠道

1. 检查是否有其他 HuggingFace 镜像
2. 或使用 modelscope Python 包（需要完整安装）

---

测试时间：2026-03-25 05:35 UTC
