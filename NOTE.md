# ModelScope 下载问题说明

## 当前状态

### ❌ ModelScope 下载不可用

经过多次测试，发现 ModelScope 的文件下载 URL 无法正常工作：

1. **返回 HTML 页面** - 下载请求返回的是模型详情页面，而不是二进制文件
2. **API 格式不稳定** - ModelScope 的公开 API 可能已经改变或需要认证
3. **文档缺失** - 官方文档中没有明确说明文件下载的正确格式

### ✅ HuggingFace 下载正常

HuggingFace 的下载功能完全正常，包括：
- 实时进度显示
- 速度监控
- 支持所有 GGUF 文件

## 建议

### 短期方案
**使用 HuggingFace 下载**

1. 访问 http://localhost:8000/admin
2. 切换到"模型下载器"
3. 来源筛选：选择 **"全部"** 或 **"HuggingFace"**
4. 选择模型，点击下载

### 可用模型（HuggingFace）

| 模型 | 大小 | 特点 |
|------|------|------|
| Qwen2.5 0.5B (Q4_K_M) | 362 MB | 最快下载，推荐一加6T |
| Qwen2.5 0.5B (Q8_0) | 505 MB | 高精度 |
| Qwen2.5 3B (Q4_K_M) | 1.9 GB | 更强性能 |

### 长期方案
如果需要 ModelScope 支持，建议：
1. 查找 ModelScope 最新的 API 文档
2. 可能需要注册 API Key
3. 或使用 ModelScope 提供 SDK（modelscope Python 包）

---

已更新时间：2026-03-25 04:45 UTC
