"""聊天相关数据模型"""
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="用户消息")
    conversation_id: str | None = Field(None, description="会话ID，新会话为空")