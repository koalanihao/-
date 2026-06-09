"""RAG 知识检索服务"""
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.chat_models.tongyi import ChatTongyi

from app.rag.store import get_vector_store

RAG_PROMPT = PromptTemplate.from_template("""你是一个专业的武术顾问。根据以下参考资料，简洁回答用户问题。

参考资料：
{context}

用户问题：{question}

回答要求：
- 基于参考资料回答，不要编造
- 语气热情有感染力，激发用户对武术的兴趣
- 控制在200字以内
- 如果参考资料不足以回答，诚实说明
""")


def search_knowledge(query: str) -> str:
    """搜索武馆知识库并返回整理后的回答"""
    store = get_vector_store()
    docs = store.similarity_search(query, k=4)

    if not docs:
        return "抱歉，知识库中暂时没有找到相关信息。"

    context = "\n".join(f"- {doc.page_content[:300]}" for doc in docs)

    model = ChatTongyi(model="qwen3-max")
    chain = RAG_PROMPT | model | StrOutputParser()

    return chain.invoke({"context": context, "question": query})