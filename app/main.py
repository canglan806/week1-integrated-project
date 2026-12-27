import json
import sys
import uuid
from pathlib import Path

# 支持直接 `python app/main.py` 时也能导入 app 包
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.config import config
from app.core.conversation import ConversationManager
from app.services.langchain_service import LangChainChatService
from app.services.rag_service import RagChatService

app = FastAPI(
    title="智能客服系统（RAG）",
    description="Week1 初期项目整合：FastAPI + LangChain + Chroma RAG",
    version="1.0.0",
)

# 对话历史管理器
conversation_manager = ConversationManager(max_history=config.MAX_HISTORY)

# 初始化大模型服务与RAG服务
if not config.DEEPSEEK_API_KEY:
    print("? 未找到 DEEPSEEK_API_KEY，请检查环境变量")
    langchain_service = None
    rag_service = None
else:
    print("? DeepSeek API 配置成功")
    langchain_service = LangChainChatService(
        api_key=config.DEEPSEEK_API_KEY,
        base_url=config.BASE_URL,
        model=config.DEEPSEEK_MODEL,
        conversation_manager=conversation_manager,
        temperature=config.DEFAULT_TEMPERATURE,
    )
    rag_service = RagChatService(
        llm_service=langchain_service,
        conversation_manager=conversation_manager,
    )


class ChatRequest(BaseModel):
    """对话请求体"""
    message: str = Field(..., min_length=1, max_length=1000, description="用户消息")
    session_id: str | None = Field(None, description="会话ID，可选")
    temperature: float = Field(0.7, ge=0, le=2, description="温度参数")


def success_response(data=None, msg="success"):
    """统一成功响应（code=0）"""
    return {"code": 0, "msg": msg, "data": data}


def error_response(code: int, msg: str, data=None):
    """统一错误响应（code != 0）"""
    return {"code": code, "msg": msg, "data": data}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Pydantic 参数校验失败 → 400 统一结构"""
    errors = [
        {"field": ".".join(str(x) for x in e["loc"]), "msg": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=400, content=error_response(400, "请求参数校验失败", errors))


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content=error_response(exc.status_code, str(exc.detail)))


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content=error_response(500, f"服务器内部错误: {str(exc)}"))


@app.get("/")
def root():
    return success_response(data={"service": "智能客服系统（RAG）", "version": "1.0.0", "status": "running"})


@app.get("/health")
def health():
    return success_response(data={"status": "healthy"})


@app.post("/api/chat")
def chat_api(request: ChatRequest):
    """同步对话接口（RAG）"""
    if langchain_service is None:
        return error_response(500, "LangChain 服务未初始化，请检查 DEEPSEEK_API_KEY")

    session_id = request.session_id or str(uuid.uuid4())
    try:
        if rag_service is not None and rag_service.rag_enabled:
            reply, sources = rag_service.rag_chat(
                session_id=session_id,
                message=request.message,
                temperature=request.temperature,
            )
            return success_response(data={"reply": reply, "session_id": session_id, "sources": sources})
        reply = langchain_service.chat(session_id=session_id, message=request.message, temperature=request.temperature)
        return success_response(data={"reply": reply, "session_id": session_id, "sources": []})
    except Exception as e:
        return error_response(500, f"对话处理异常: {str(e)}")


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest):
    """流式对话接口（SSE 分段返回）"""
    if langchain_service is None:
        raise HTTPException(status_code=500, detail="LangChain 服务未初始化")

    session_id = request.session_id or str(uuid.uuid4())

    def generate():
        try:
            stream = (
                rag_service.stream_rag_chat(session_id=session_id, message=request.message, temperature=request.temperature)
                if rag_service is not None and rag_service.rag_enabled
                else langchain_service.stream_chat(session_id=session_id, message=request.message, temperature=request.temperature)
            )
            for chunk in stream:
                payload = {"content": chunk, "done": False}
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            done_payload = {"content": "[DONE]", "done": True, "session_id": session_id}
            yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"
        except Exception as e:
            err_payload = {"content": f"流式对话异常: {str(e)}", "done": True, "session_id": session_id}
            yield f"data: {json.dumps(err_payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )


@app.post("/api/chat/reset")
def reset_chat(session_id: str = "default"):
    """清空指定 session 的对话历史"""
    conversation_manager.clear_session(session_id)
    return success_response(data={"session_id": session_id}, msg="会话历史已清空")


if __name__ == "__main__":
    uvicorn.run("app.main:app", host=config.HOST, port=config.PORT, reload=True)
