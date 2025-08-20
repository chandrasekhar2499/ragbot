import os
from typing import Tuple
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from langchain_community.vectorstores import FAISS

SYSTEM_PROMPT = (
    "You are a precise RAG assistant. Answer using ONLY the provided context. "
    "Add inline numeric markers like [1], [2] where relevant. "
    "Finish with a 'Sources' list, each mapping [n] to (filename p.N). "
    "If you cannot find the answer, say you don't know and suggest where to look."
)

def format_context(docs) -> Tuple[str, str]:
    blocks = []
    sources = []
    seen = set()
    for i, d in enumerate(docs, start=1):
        src = d.metadata.get('source', 'doc.pdf')
        page = d.metadata.get('page', '')
        page_str = f" p.{page}" if page else ""
        blocks.append(f"[[{i}]] ({src}{page_str})\n{d.page_content}")
        key = (src, page)
        if key not in seen:
            seen.add(key)
            sources.append(f"[{i}] {src}{page_str}")
    return "\n\n---\n\n".join(blocks), "\n".join(sources)

def answer(question: str, retriever: FAISS, k: int = 6, model: str = None, temperature: float = 0.2) -> str:
    docs = retriever.similarity_search(question, k=k)
    if not docs:
        return "I couldn't find anything relevant in the indexed documents. Try uploading or re-indexing."

    ctx, citations = format_context(docs)
    model = model or os.getenv("CHAT_MODEL", "gpt-4o-mini")
    llm = ChatOpenAI(model=model, temperature=temperature)

    system = SystemMessage(content=SYSTEM_PROMPT)
    user = HumanMessage(content=(
        f"Question: {question}\n\nContext:\n{ctx}\n\n"
        "Return a helpful answer with inline [n] markers and a final 'Sources' section."
    ))

    res = llm.invoke([system, user])
    text = getattr(res, 'content', str(res))
    if "Sources:" not in text:
        text += f"\n\nSources:\n{citations}"
    return text
