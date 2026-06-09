"""ChromaDB 向量存储"""
import re
from pathlib import Path
from zipfile import ZipFile

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.vectorstores import Chroma

from app.core.config import settings

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data"
CHROMA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "chroma_db"

embeddings = DashScopeEmbeddings(model="text-embedding-v4")
splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)


def _parse_docx(filepath: Path) -> str:
    with ZipFile(filepath) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    texts = re.findall(r"<w:t[^>]*>([^<]+)</w:t>", xml)
    return "".join(texts)


def load_documents() -> list[Document]:
    docs = []
    for filepath in DATA_DIR.glob("*.docx"):
        if filepath.name in ("课程介绍.docx", "武馆各馆地址.docx"):
            continue
        text = _parse_docx(filepath)
        if text.strip():
            docs.append(Document(page_content=text, metadata={"source": filepath.name}))
    return docs


def build_vector_store(force_rebuild: bool = False) -> Chroma:
    persist_path = str(CHROMA_DIR)

    if not force_rebuild and CHROMA_DIR.exists() and any(CHROMA_DIR.iterdir()):
        return Chroma(persist_directory=persist_path, embedding_function=embeddings)

    documents = load_documents()
    if not documents:
        raise ValueError("未找到可索引的武馆文档")

    chunks = splitter.split_documents(documents)
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_path,
    )
    return vector_store


def get_retriever(k: int = 4):
    store = build_vector_store()
    return store.as_retriever(search_kwargs={"k": k})


_vector_store = None

def get_vector_store() -> Chroma:
    global _vector_store
    if _vector_store is None:
        _vector_store = build_vector_store()
    return _vector_store