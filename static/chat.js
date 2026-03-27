// 聊天界面逻辑

console.log('chat.js 已加载');

const chatBody = document.getElementById('chat-body');
const typingIndicator = document.getElementById('typing');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const errorDiv = document.getElementById('error');
const statusDiv = document.getElementById('status');

console.log('DOM 元素:', { chatBody, typingIndicator, userInput, sendBtn, errorDiv, statusDiv });

let messages = [];
let availableModels = [];

// 检测是否为移动设备
function isMobile() {
    return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent) ||
           window.innerWidth <= 768;
}

// 初始化
(async function init() {
    console.log('初始化聊天界面...');

    await loadModels();

    // 恢复之前的对话
    const savedMessages = localStorage.getItem('chat_messages');
    if (savedMessages) {
        messages = JSON.parse(savedMessages);
        messages.forEach(msg => appendMessage(msg.role, msg.content));
    }

    console.log('初始化完成');
})();

// 加载可用模型
async function loadModels() {
    try {
        const res = await fetch('/v1/models');
        const data = await res.json();

        availableModels = data.data;

        const select = document.getElementById('model-select');

        if (availableModels.length === 0) {
            select.innerHTML = '<option value="">没有可用模型</option>';
            statusDiv.textContent = '❌ 没有可用模型，请先下载';
            statusDiv.style.color = '#c62828';
            sendBtn.disabled = true;
            userInput.disabled = true;
            userInput.placeholder = '请先下载模型...';
        } else {
            select.innerHTML = availableModels.map(m =>
                `<option value="${m.id}" ${m.loaded ? '' : ''}>${m.id} ${m.loaded ? '✅' : ''}</option>`
            ).join('');

            const loadedCount = availableModels.filter(m => m.loaded).length;
            statusDiv.textContent = `${availableModels.length} 个模型可用 (${loadedCount} 个已加载)`;
            statusDiv.style.color = '#4caf50';
            sendBtn.disabled = false;
            userInput.disabled = false;
            userInput.placeholder = '输入你的问题...';
        }
    } catch (e) {
        statusDiv.textContent = '❌ 无法加载模型';
        statusDiv.style.color = '#c62828';
        console.error(e);
        sendBtn.disabled = true;
        userInput.disabled = true;
    }
}

// 发送消息
async function sendMessage() {
    const content = userInput.value.trim();
    if (!content) return;

    const model = document.getElementById('model-select').value;
    if (!model) {
        showError('请先选择一个模型');
        return;
    }

    const temp = parseFloat(document.getElementById('temperature').value);
    const maxTokens = parseInt(document.getElementById('max-tokens').value);
    const systemPrompt = document.getElementById('system-prompt').value;

    // 检查是否为移动端
    const mobileMode = isMobile();
    console.log(`运行模式: ${mobileMode ? '移动端（一次性显示）' : '桌面端（流式显示）'}`);

    // 清空输入框
    userInput.value = '';
    userInput.style.height = 'auto';

    // 添加用户消息
    appendMessage('user', content);
    messages.push({ role: 'user', content });

    // 禁用发送按钮
    sendBtn.disabled = true;
    hideError();

    // 移动端：不显示任何东西
    // 桌面端：创建空的助手消息
    if (!mobileMode) {
        appendMessage('assistant', '');
        console.log('已创建空的助手消息（桌面端）');
    }


    try {
        // 构建消息列表
        let apiMessages = [];
        if (systemPrompt) {
            apiMessages.push({ role: 'system', content: systemPrompt });
        }
        apiMessages.push(...messages);
        
        const res = await fetch('/v1/chat/completions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                model: model,
                messages: apiMessages,
                temperature: temp,
                max_tokens: maxTokens,
                stream: true
            })
        });
        
        if (!res.ok) {
            throw new Error(`API 错误: ${res.status}`);
        }
        
        // 流式读取响应
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let fullContent = '';

        // 根据模式选择更新策略
        if (!mobileMode) {
            // 桌面端：流式更新
            let lastUpdateTime = 0;
            const UPDATE_INTERVAL = 100;

            while (true) {
                const { done, value } = await reader.read();
                if (done) {
                    console.log('流式读取完成');
                    break;
                }

                const chunk = decoder.decode(value);
                const lines = chunk.split('\n');

                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6);
                        if (data === '[DONE]') continue;

                        try {
                            const json = JSON.parse(data);
                            if (json.choices && json.choices[0]?.delta?.content) {
                                const newContent = json.choices[0].delta.content;
                                fullContent += newContent;

                                // 批量更新：检查是否需要更新 DOM
                                const now = Date.now();
                                if (now - lastUpdateTime >= UPDATE_INTERVAL) {
                                    updateLastAssistantMessage(fullContent);
                                    lastUpdateTime = now;
                                }
                            } else if (json.error) {
                                throw new Error(json.error);
                            }
                        } catch (e) {
                            // 忽略解析错误
                        }
                    }
                }
            }

            // 确保最后一次更新
            updateLastAssistantMessage(fullContent);

        } else {
            // 移动端：收集所有内容后一次性显示
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value);
                const lines = chunk.split('\n');

                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6);
                        if (data === '[DONE]') continue;

                        try {
                            const json = JSON.parse(data);
                            if (json.choices && json.choices[0]?.delta?.content) {
                                fullContent += json.choices[0].delta.content;
                            }
                        } catch (e) {
                            // 忽略解析错误
                        }
                    }
                }
            }

            // 移动端：一次性显示（不显示 typing）
            appendMessage('assistant', fullContent);
            console.log(`移动端：一次性显示，内容长度: ${fullContent.length}`);
        }
        
        // 保存助手回复
        messages.push({ role: 'assistant', content: fullContent });
        saveMessages();
        
    } catch (e) {
        showError(`错误: ${e.message}`);
        console.error(e);
        
        // 如果没有内容，显示错误消息
        if (mobileMode || !document.querySelector('.message.ai .message-content:last-child')) {
            appendMessage('assistant', '抱歉，发生了错误。请稍后再试。');
        }
    } finally {
        sendBtn.disabled = false;
        userInput.focus();
    }
}

// 添加消息到界面
function appendMessage(role, content) {
    console.log(`appendMessage: role=${role}, content.length=${content.length}`);

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const avatar = document.createElement('div');
    avatar.className = `avatar ${role}`;
    avatar.textContent = role === 'user' ? '👤' : '🤖';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.innerHTML = escapeHtml(content).replace(/\n/g, '<br>');
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    
    // 插入到 typing 之前
    chatBody.insertBefore(messageDiv, typingIndicator);
    
    // 使用 requestAnimationFrame 确保浏览器完成渲染
    requestAnimationFrame(() => {
        // 强制重绘
        messageDiv.style.display = 'none';
        messageDiv.offsetHeight; // 触发重排
        messageDiv.style.display = '';
    });
    
    scrollToBottom();
}

// 更新最后一条助手消息（流式）
function updateLastAssistantMessage(content) {
    // 获取所有 AI 消息，排除 typing 指示器
    const messages = chatBody.querySelectorAll('.message.ai');

    if (messages.length > 0) {
        // 最后一个 AI 消息就是我们要更新的
        const lastAssistant = messages[messages.length - 1];
        const contentDiv = lastAssistant.querySelector('.message-content');
        if (contentDiv) {
            const escapedContent = escapeHtml(content).replace(/\n/g, '<br>');
            contentDiv.innerHTML = escapedContent;
            scrollToBottom();
        }
    }
}

// 显示/隐藏输入中指示器（移动端禁用）
function showTyping(show) {
    // 移动端完全禁用 typing 指示器
    // 因为它可能遮挡新消息
    return;
}

// 显示错误
function showError(message) {
    errorDiv.textContent = message;
    errorDiv.classList.add('show');
    setTimeout(() => errorDiv.classList.remove('show'), 5000);
}

function hideError() {
    errorDiv.classList.remove('show');
}

// 滚动到底部
function scrollToBottom() {
    chatBody.scrollTop = chatBody.scrollHeight;
}

// 切换设置
function toggleSettings() {
    const settings = document.getElementById('settings');
    settings.classList.toggle('show');
}

// 保存消息到 localStorage
function saveMessages() {
    // 只保存最近 50 条消息
    const recentMessages = messages.slice(-50);
    localStorage.setItem('chat_messages', JSON.stringify(recentMessages));
}

// HTML 转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 自动调整 textarea 高度
userInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 150) + 'px';
});
