"""
Ingest HR policy markdown files into ChromaDB.

Chunking: by markdown heading sections (level 1-3), then by ~600-char chunks.
Embeddings: sentence-transformers/all-MiniLM-L6-v2 (local, free, fast).
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

POLICIES_DIR = Path(__file__).resolve().parents[1] / "policies"
CHROMA_DIR = Path(__file__).parent / "chroma_db"
COLLECTION = "hr_policies"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model: SentenceTransformer | None = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def get_chroma() -> chromadb.api.ClientAPI:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(
        path=str(CHROMA_DIR), settings=Settings(anonymized_telemetry=False)
    )


def _chunk_markdown(text: str, max_chars: int = 600) -> list[tuple[str, str]]:
    """Returns [(section_header, chunk_text), ...]. Splits by heading then size."""
    lines = text.splitlines()
    sections: list[tuple[str, list[str]]] = []
    current_header = "Overview"
    buf: list[str] = []
    for line in lines:
        m = re.match(r"^(#{1,3})\s+(.+)$", line)
        if m:
            if buf:
                sections.append((current_header, buf))
            current_header = m.group(2).strip()
            buf = []
        else:
            buf.append(line)
    if buf:
        sections.append((current_header, buf))

    out: list[tuple[str, str]] = []
    for header, body_lines in sections:
        body = "\n".join(body_lines).strip()
        if not body:
            continue
        # If too long, split further
        if len(body) <= max_chars:
            out.append((header, body))
            continue
        paragraphs = re.split(r"\n\s*\n", body)
        cur = ""
        for p in paragraphs:
            if len(cur) + len(p) + 2 <= max_chars:
                cur = (cur + "\n\n" + p).strip()
            else:
                if cur:
                    out.append((header, cur))
                cur = p
        if cur:
            out.append((header, cur))
    return out


def main() -> None:
    client = get_chroma()
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    coll = client.create_collection(
        COLLECTION, metadata={"hnsw:space": "cosine"}
    )

    model = get_model()
    docs, metadatas, ids = [], [], []
    n_files = 0
    for path in sorted(POLICIES_DIR.glob("*.md")):
        n_files += 1
        text = path.read_text(encoding="utf-8")
        title = path.stem.replace("_", " ").title()
        chunks = _chunk_markdown(text)
        for header, chunk in chunks:
            docs.append(f"# {title} — {header}\n\n{chunk}")
            metadatas.append({
                "source": path.name,
                "title": title,
                "section": header,
            })
            ids.append(str(uuid.uuid4()))

    print(f"Embedding {len(docs)} chunks from {n_files} files…")
    embeddings = model.encode(docs, show_progress_bar=False, convert_to_numpy=True).tolist()
    coll.add(documents=docs, embeddings=embeddings, metadatas=metadatas, ids=ids)
    print(f"Indexed {coll.count()} chunks into '{COLLECTION}' at {CHROMA_DIR}")


if __name__ == "__main__":
    main()
