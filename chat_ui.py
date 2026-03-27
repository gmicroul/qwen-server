"""
Web 聊天界面
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/chat", include_in_schema=False)


@router.get("/", response_class=HTMLResponse)
async def chat_ui(request: Request):
    """聊天界面"""
    return """
<!DOCTYPE html>
<html>
<head>
    <title>Chat - Qwen Server</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
               background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
               min-height: 100vh; padding: 10px; }

        .container { max-width: 900px; margin: 0 auto; width: 100%; }

        .chat-card { background: white; border-radius: 16px; box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                     overflow: hidden; display: flex; flex-direction: column; height: calc(100vh - 80px); }
        
        .chat-header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                       padding: 20px; color: white; display: flex; align-items: center; gap: 15px; }
        .chat-header h1 { font-size: 24px; font-weight: 600; }
        .chat-header .status { background: rgba(255,255,255,0.2); padding: 8px 16px;
                               border-radius: 20px; font-size: 14px; }
        
        .chat-body { flex: 1; overflow-y: auto; padding: 20px; background: #f5f5f5; }
        
        .message { margin-bottom: 20px; display: flex; align-items: flex-start; gap: 12px; }
        .message.user { flex-direction: row-reverse; }
        
        .avatar { width: 40px; height: 40px; border-radius: 50%; display: flex; align-items: center;
                  justify-content: center; font-size: 20px; }
        .avatar.ai { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; }
        .avatar.user { background: #4caf50; color: white; }
        
        .message-content { max-width: 70%; min-width: unset; padding: 15px 20px; border-radius: 16px;
                          word-wrap: break-word; font-size: 15px; line-height: 1.5; }
        .message.ai .message-content { background: white; border: 1px solid #e0e0e0;
                                       border-top-left-radius: 4px; }
        .message.user .message-content { background: #4caf50; color: white;
                                       border-top-right-radius: 4px; }
        
        .typing { display: none !important; visibility: hidden !important; opacity: 0 !important;
                  padding: 0; margin: 0; width: 0; height: 0; }
        .typing span { display: inline-block; width: 8px; height: 8px; background: #666;
                       border-radius: 50%; margin: 0 3px; animation: bounce 1.4s infinite; }
        .typing span:nth-child(2) { animation-delay: 0.2s; }
        .typing span:nth-child(3) { animation-delay: 0.4s; }
        
        @keyframes pulse { 0%, 100% { opacity: 0.5; } 50% { opacity: 1; } }
        @keyframes bounce { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-8px); } }
        
        .chat-footer { padding: 20px; background: white; border-top: 1px solid #e0e0e0; }
        
        .controls { display: flex; gap: 15px; margin-bottom: 15px; }
        .controls select, .controls input { flex: 1; padding: 12px 16px; border: 1px solid #ddd;
                                          border-radius: 8px; font-size: 14px; background: white; }
        
        .input-area { display: flex; gap: 10px; }
        .input-area textarea { flex: 1; padding: 15px; border: 1px solid #ddd; 
                               border-radius: 12px; font-size: 15px; resize: none;
                               font-family: inherit; min-height: 60px; max-height: 150px; }
        .input-area button { padding: 15px 30px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                             color: white; border: none; border-radius: 12px; font-size: 16px;
                             font-weight: 600; cursor: pointer; transition: transform 0.2s; }
        .input-area button:hover { transform: scale(1.05); }
        .input-area button:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
        
        .settings { display: none; padding: 20px; background: #f9f9f9; border-top: 1px solid #e0e0e0; }
        .settings.show { display: block; }
        .settings-row { display: flex; gap: 20px; margin-bottom: 15px; }
        .settings-group { flex: 1; }
        .settings-group label { display: block; font-size: 14px; color: #666; margin-bottom: 5px; }
        .settings-group input[type="range"] { width: 100%; }
        .settings-group input[type="number"] { width: 80px; padding: 8px; 
                                              border: 1px solid #ddd; border-radius: 6px; }
        
        .error { background: #ffebee; color: #c62828; padding: 15px; border-radius: 8px;
                 margin: 10px 0; display: none; }
        .error.show { display: block; }

        /* 移动端适配 */
        @media (max-width: 768px) {
            body { padding: 5px; }
            .chat-card { border-radius: 8px; height: calc(100vh - 60px); }
            .chat-header { padding: 15px; }
            .chat-header h1 { font-size: 18px; }
            .avatar { width: 32px; height: 32px; font-size: 16px; }
            .message { margin-bottom: 12px; gap: 8px; }
            .message-content { max-width: 80%; padding: 10px 15px; font-size: 14px; }
            .chat-body { padding: 10px; }
            .chat-footer { padding: 10px; }
            .controls { flex-direction: column; gap: 8px; margin-bottom: 8px; }
            .controls select, .controls input { width: 100%; }
            .input-area textarea { font-size: 14px; padding: 10px; }
            .input-area button { padding: 10px 20px; font-size: 14px; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="chat-card">
            <div class="chat-header">
                <div class="avatar ai">🤖</div>
                <h1>AI Chat</h1>
                <div class="status" id="status">就绪</div>
            </div>
            
            <div class="chat-body" id="chat-body">
                <div class="message ai">
                    <div class="avatar ai">🤖</div>
                    <div class="message-content">
                        你好！我是 AI 助手。请问有什么可以帮你的吗？
                    </div>
                </div>
            </div>
            
            <div class="error" id="error"></div>
            
            <div class="chat-footer">
                <div class="controls">
                    <select id="model-select">
                        <option value="qwen3.5-0.8b">qwen3.5-0.8b</option>
                    </select>
                    <input type="text" id="system-prompt" placeholder="系统提示（可选）" 
                           value="你是一个有帮助的AI助手。">
                    <button onclick="toggleSettings()" style="padding: 12px 20px; background: #6c757d;">
                        ⚙️ 设置
                    </button>
                </div>
                
                <div class="input-area">
                    <textarea id="user-input" placeholder="输入你的问题..." 
                              onkeydown="if(event.key==='Enter' && !event.shiftKey){event.preventDefault();sendMessage();}"></textarea>
                    <button onclick="sendMessage()" id="send-btn">发送</button>
                </div>
            </div>
            
            <div class="settings" id="settings">
                <div class="settings-row">
                    <div class="settings-group">
                        <label>Temperature: <span id="temp-value">0.7</span></label>
                        <input type="range" id="temperature" min="0" max="2" step="0.1" value="0.7" oninput="document.getElementById('temp-value').textContent=this.value">
                    </div>
                    <div class="settings-group">
                        <label>Max Tokens: <span id="tokens-value">512</span></label>
                        <input type="number" id="max-tokens" min="1" max="4096" value="512" 
                               onchange="document.getElementById('tokens-value').textContent=this.value">
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="/static/chat.min.js?v=14"></script>
</body>
</html>
"""
