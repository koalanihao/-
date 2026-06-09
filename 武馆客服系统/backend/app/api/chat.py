"""聊天接口 — SSE 流式响应"""
import uuid
import asyncio
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import select

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import verify_api_key
from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.chat import ChatRequest

router = APIRouter(prefix="/chat", tags=["智能对话"], dependencies=[Depends(verify_api_key)])
_executor = ThreadPoolExecutor(max_workers=4)


@router.post("")
async def chat(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    conv_id = request.conversation_id or str(uuid.uuid4())

    # 加载或创建会话
    result = await db.execute(select(Conversation).where(Conversation.id == conv_id))
    conv = result.scalar_one_or_none()
    if not conv:
        conv = Conversation(id=conv_id, title=request.message[:50])
        db.add(conv)
        await db.flush()

    # 加载历史消息
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conv_id)
        .order_by(Message.created_at)
        .limit(20)
    )
    history = [{"role": m.role, "content": m.content} for m in result.scalars().all()]

    user_msg = Message(conversation_id=conv_id, role="user", content=request.message)
    db.add(user_msg)
    await db.flush()

    async def event_stream():
        from app.services.agent import get_agent_response
        full_response = ""
        try:
            async for chunk in get_agent_response(conv_id, request.message, history):
                full_response += chunk
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"

        assistant_msg = Message(conversation_id=conv_id, role="assistant", content=full_response)
        db.add(assistant_msg)
        await db.commit()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )