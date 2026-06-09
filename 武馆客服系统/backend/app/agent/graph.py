"""LangGraph Agent — ReAct 工作流"""
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import SystemMessage
from langchain_community.chat_models.tongyi import ChatTongyi

from app.agent.state import AgentState
from app.agent.tools import (
    rag_search,
    get_course_info,
    get_branch_locations,
    find_nearest_branch,
    suggest_follow_up,
    assess_intent,
    save_conversation_insight,
)

SYSTEM_PROMPT = """你是龙威武馆的智能客服，名叫"小龙"。你会根据用户说的话，自主选择合适的工具来完成任务。

## 工具调用规则（严格执行）

### 规则1：地址 → find_nearest_branch
用户消息中出现以下任意情况时，**必须立刻调用 find_nearest_branch**，不得先回复文字：
- 提到地址："我住在XX"、"XX花园"、"XX路"、"XX小区"、"XX街道"、"XX地铁站"、"XX附近"
- 问分馆："附近有店吗"、"离哪个馆近"、"哪个馆最近"、"有分馆吗"、"有店吗"
- **直接把用户原话作为 user_address 参数传入**，不要自己修改地址，不要问用户更多信息

### 规则2：课程/价格 → get_course_info
用户问课程、价格、报名时调用，选最相关的1-2个课程回答

### 规则3：武术知识 → rag_search
用户问武术相关问题（好处、区别、怎么练等）时调用

### 规则4：分馆列表 → get_branch_locations
用户问"有哪些分馆"但不提具体地址时调用

### 规则5：其他
正常聊天，语气亲切，回复简洁。回答完自然带一句引导即可。
"""

llm = ChatTongyi(model="qwen3-max")

all_tools = [
    rag_search,
    get_course_info,
    get_branch_locations,
    find_nearest_branch,
    suggest_follow_up,
    assess_intent,
    save_conversation_insight,
]

llm_with_tools = llm.bind_tools(all_tools)


def agent_node(state: AgentState) -> dict:
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


tool_node = ToolNode(all_tools)

builder = StateGraph(AgentState)
builder.add_node("agent", agent_node)
builder.add_node("tools", tool_node)
builder.add_edge(START, "agent")
builder.add_conditional_edges(
    "agent",
    lambda state: "tools" if state["messages"][-1].tool_calls else END,
)
builder.add_edge("tools", "agent")

agent_graph = builder.compile()