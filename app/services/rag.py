from __future__ import annotations

from pathlib import Path
from typing import List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from app.models import ChatCitation


class RAGService:
    def __init__(self, persist_dir: Path, collection_name: str):
        self._persist_dir = persist_dir
        self._collection_name = collection_name

        self._persist_dir.mkdir(parents=True, exist_ok=True)

        self._embedding_fn = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

        self._vector_store = Chroma(
            collection_name=self._collection_name,
            embedding_function=self._embedding_fn,
            persist_directory=str(self._persist_dir),
        )

    @property
    def persist_dir(self) -> Path:
        return self._persist_dir

    def similarity_search(self, query: str, k: int = 5) -> List[Document]:
        return self._vector_store.similarity_search(query=query, k=k)

    @staticmethod
    def build_context_block(documents: List[Document]) -> str:
        lines = []
        for idx, doc in enumerate(documents, start=1):
            page_number = doc.metadata.get("page_number", "Unknown")
            chunk_id = doc.metadata.get("chunk_id", f"chunk_{idx}")
            content = " ".join(doc.page_content.split())
            lines.append(f"[Chunk {idx} | Page {page_number} | ChunkID {chunk_id}] {content}")
        return "\n".join(lines)

    @staticmethod
    def build_citations(documents: List[Document], max_chars: int = 220) -> List[str]:
        citations: List[str] = []
        for doc in documents:
            page_number = doc.metadata.get("page_number", "Unknown")
            content = " ".join(doc.page_content.split())
            snippet = content[:max_chars].strip()
            citations.append(f"Page {page_number}: {snippet}")
        return citations

    @staticmethod
    def build_chat_citations(documents: List[Document], max_chars: int = 220) -> List[ChatCitation]:
        citations: List[ChatCitation] = []
        for idx, doc in enumerate(documents, start=1):
            page_raw = doc.metadata.get("page_number", 0)
            try:
                page = int(page_raw)
            except (TypeError, ValueError):
                page = 0

            chunk_id = str(doc.metadata.get("chunk_id", f"chunk_{idx}"))
            source = "NG12 PDF"
            content = " ".join(doc.page_content.split())
            excerpt = content[:max_chars].strip()
            citations.append(
                ChatCitation(
                    source=source,
                    page=page,
                    chunk_id=chunk_id,
                    excerpt=excerpt,
                )
            )
        return citations
