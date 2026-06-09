"""Agent 服务 — 对接 LangGraph"""
import asyncio
import re
from typing import AsyncGenerator
from concurrent.futures import ThreadPoolExecutor

from app.agent.graph import agent_graph

_executor = ThreadPoolExecutor(max_workers=4)


def _run_agent(user_message: str, history: list[dict]) -> str:
    messages = history + [{"role": "user", "content": user_message}]
    result = agent_graph.invoke({"messages": messages})
    msgs = result.get("messages", [])
    for msg in reversed(msgs):
        if hasattr(msg, "content") and msg.content:
            return msg.content
    return "抱歉，我暂时无法处理您的问题。"


async def get_agent_response(conversation_id: str, user_message: str, history: list[dict] = None) -> AsyncGenerator[str, None]:
    if history is None:
        history = []
    loop = asyncio.get_event_loop()
    response = await loop.run_in_executor(_executor, _run_agent, user_message, history)

    chunks = re.split(r"(?<=[。！？\n])", response)
    chunks = [c for c in chunks if c.strip()]
    if not chunks:
        yield response
        return
    for chunk in chunks:
        yield chunk
        await asyncio.sleep(0.03)
