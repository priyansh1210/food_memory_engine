"""RAG retrieval + answer synthesis with Gemini + citations."""
from __future__ import annotations

from dataclasses import dataclass

from common.llm import generate
from rag.ingest import COLLECTION, get_chroma, get_model


@dataclass
class Citation:
    source: str
    title: str
    section: str
    snippet: str


@dataclass
class RAGAnswer:
    question: str
    answer: str
    citations: list[Citation]


SYSTEM = """You are an HR policy assistant for Acme. Answer using ONLY the provided policy excerpts.

Style:
- Be concise and specific. Quote numbers, days, and procedures from the source.
- Cite sources inline as [#1], [#2] matching the numbered excerpts.
- If the excerpts do not contain the answer, say so plainly — do not invent policy.
- Do not give legal advice; refer the user to HRBP for edge cases."""


def retrieve(query: str, k: int = 4) -> list[Citation]:
    coll = get_chroma().get_collection(COLLECTION)
    emb = get_model().encode([query], convert_to_numpy=True).tolist()
    res = coll.query(query_embeddings=emb, n_results=k)
    citations: list[Citation] = []
    for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
        citations.append(Citation(
            source=meta.get("source", "?"),
            title=meta.get("title", "?"),
            section=meta.get("section", "?"),
            snippet=doc,
        ))
    return citations


def answer(question: str, k: int = 4) -> RAGAnswer:
    cites = retrieve(question, k=k)
    context = "\n\n".join(
        f"[#{i+1}] Source: {c.source} · Section: {c.section}\n{c.snippet}"
        for i, c in enumerate(cites)
    )
    prompt = (
        f"Question: {question}\n\n"
        f"Policy excerpts:\n{context}\n\n"
        "Answer the question using only the excerpts. Cite sources as [#n]."
    )
    text = generate(prompt, system=SYSTEM, temperature=0.1, max_tokens=700)
    return RAGAnswer(question=question, answer=text, citations=cites)


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "How many days of maternity leave does Acme offer and how do I apply?"
    res = answer(q)
    print(f"Q: {res.question}\n")
    print(res.answer)
    print("\n--- Citations ---")
    for i, c in enumerate(res.citations, 1):
        print(f"[#{i}] {c.source} :: {c.section}")
