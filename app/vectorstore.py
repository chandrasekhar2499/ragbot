import os
from pathlib import Path
from typing import List, Optional

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.docstore.document import Document

INDEX_DIR = Path("index")
UPLOADS_DIR = Path("uploads")
INDEX_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)

def get_embeddings(model: Optional[str] = None):
    model = model or os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    return OpenAIEmbeddings(model=model)

def load_index(emb=None) -> Optional[FAISS]:
    emb = emb or get_embeddings()
    if not any(INDEX_DIR.iterdir()):
        return None
    return FAISS.load_local(str(INDEX_DIR), emb, allow_dangerous_deserialization=True)

def save_index(vs: FAISS):
    vs.save_local(str(INDEX_DIR))

def clear_index():
    for p in INDEX_DIR.glob("*"):
        try: p.unlink()
        except: pass

def list_indexed_files():
    return sorted([p.name for p in UPLOADS_DIR.glob("*.pdf")])

def ingest_pdfs(filepaths: List[Path], emb=None) -> int:
    emb = emb or get_embeddings()
    docs: List[Document] = []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        separators=["\n\n", "\n", " ", ""],
    )

    for fp in filepaths:
        loader = PyPDFLoader(str(fp))
        pages = loader.load()
        for p in pages:
            src = fp.name
            page = p.metadata.get('page', p.metadata.get('page_number', None))
            p.metadata = {**p.metadata, 'source': src, 'page': page}
            chunks = splitter.split_documents([p])
            docs.extend(chunks)

    if not docs:
        return 0

    vs = load_index(emb)
    if vs is None:
        vs = FAISS.from_documents(docs, emb)
    else:
        vs.add_documents(docs)

    save_index(vs)
    return len(docs)
