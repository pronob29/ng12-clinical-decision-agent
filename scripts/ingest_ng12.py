from __future__ import annotations

import argparse
from pathlib import Path
import shutil

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest NG12 PDF into local ChromaDB")
    parser.add_argument("pdf_path", type=str, help="Path to NG12 PDF")
    parser.add_argument(
        "--persist-dir",
        type=str,
        default="./chroma_db",
        help="Directory for persistent Chroma data",
    )
    parser.add_argument(
        "--collection-name",
        type=str,
        default="ng12_guidelines",
        help="Chroma collection name",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing persist directory before ingestion",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    pdf_path = Path(args.pdf_path).resolve()
    persist_dir = Path(args.persist_dir).resolve()

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if args.reset and persist_dir.exists():
        shutil.rmtree(persist_dir)

    persist_dir.mkdir(parents=True, exist_ok=True)

    loader = PyPDFLoader(str(pdf_path))
    pages = loader.load()

    for page in pages:
        zero_based_page = int(page.metadata.get("page", 0))
        page.metadata["page_number"] = zero_based_page + 1
        page.metadata["source"] = str(pdf_path)

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents(pages)

    per_page_counter: dict[int, int] = {}
    for chunk in chunks:
        if "page_number" not in chunk.metadata:
            zero_based_page = int(chunk.metadata.get("page", 0))
            chunk.metadata["page_number"] = zero_based_page + 1
        page_number = int(chunk.metadata.get("page_number", 0))
        ordinal = per_page_counter.get(page_number, 0) + 1
        per_page_counter[page_number] = ordinal
        chunk.metadata["chunk_id"] = f"ng12_{page_number:04d}_{ordinal:02d}"

    embedding_fn = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    vector_store = Chroma(
        collection_name=args.collection_name,
        persist_directory=str(persist_dir),
        embedding_function=embedding_fn,
    )

    vector_store.add_documents(chunks)

    print(f"Ingested {len(chunks)} chunks from {len(pages)} pages into {persist_dir}")


if __name__ == "__main__":
    main()
