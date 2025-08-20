import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv

import streamlit as st

from vectorstore import ingest_pdfs, load_index, get_embeddings, list_indexed_files, clear_index, UPLOADS_DIR
from rag import answer

load_dotenv()

st.set_page_config(page_title="RAG (FAISS) — Streamlit", page_icon="📎", layout="wide")

st.sidebar.title("📚 Document Manager")
with st.sidebar:
    uploaded = st.file_uploader("Upload PDF(s)", type=["pdf"], accept_multiple_files=True)
    if uploaded:
        paths: List[Path] = []
        for f in uploaded:
            dest = UPLOADS_DIR / f.name
            dest.write_bytes(f.getbuffer())
            paths.append(dest)
        with st.spinner("Indexing with FAISS…"):
            count = ingest_pdfs(paths, emb=get_embeddings())
        st.success(f"Indexed {count} chunks from {len(paths)} file(s).", icon="✅")

    st.subheader("Indexed files")
    files = list_indexed_files()
    if files:
        for name in files:
            st.write("• ", name)
    else:
        st.caption("No PDFs indexed yet.")

    st.divider()
    st.subheader("Settings")
    k = st.slider("Results (k)", 2, 10, 6)
    temp = st.slider("Creativity (temperature)", 0.0, 1.0, 0.2)

    st.divider()
    st.subheader("Danger zone")
    if st.button("🧨 Clear index"):
        clear_index()
        st.toast("Index cleared.")

st.title("RAG Chat — FAISS + Streamlit")
st.caption("Upload PDFs in the sidebar, then ask anything. I’ll add citations like [1] mapped to (filename p.N).")

if "history" not in st.session_state:
    st.session_state.history = [
        ("assistant", "Hi! Upload some PDFs on the left and ask a question. I’ll cite my sources."),
    ]

container = st.container()
with container:
    for role, msg in st.session_state.history:
        if role == "user":
            st.chat_message("user").markdown(msg)
        else:
            st.chat_message("assistant").markdown(msg)

query = st.chat_input("Ask a question about your PDFs…")
if query:
    st.session_state.history.append(("user", query))
    with st.spinner("Thinking…"):
        vs = load_index(get_embeddings())
        if vs is None:
            st.session_state.history.append(("assistant", "Index is empty. Upload PDFs in the sidebar first."))
        else:
            try:
                ans = answer(query, vs, k=k, model=os.getenv("CHAT_MODEL", "gpt-4o-mini"), temperature=temp)
            except Exception as e:
                ans = f"⚠️ Error: {e}"
            st.session_state.history.append(("assistant", ans))

    st.rerun()
