"""LangGraph Agent 状态定义"""
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    context: dict          # {"intent": str, "user_city": str, ...}
    tool_results: dict     # {tool_name: result, ...}