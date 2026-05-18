"""Simple RAG retrieval over local knowledge base files."""

import os
from pathlib import Path
from typing import List, Tuple

# Knowledge base directory
KB_DIR = Path(__file__).parent.parent / "knowledge_base"


def load_documents() -> dict[str, str]:
    """Load all text documents from the knowledge base."""
    documents = {}
    for file_path in KB_DIR.glob("*.txt"):
        with open(file_path, "r", encoding="utf-8") as f:
            documents[file_path.stem] = f.read()
    return documents


def simple_tokenize(text: str) -> set[str]:
    """Simple tokenization: lowercase and split on non-alphanumeric."""
    import re

    words = re.findall(r"\b[a-z]+\b", text.lower())
    return set(words)


def calculate_relevance(query_tokens: set[str], doc_tokens: set[str]) -> float:
    """Calculate relevance score based on token overlap."""
    if not query_tokens or not doc_tokens:
        return 0.0
    overlap = query_tokens & doc_tokens
    return len(overlap) / len(query_tokens)


def retrieve_relevant_context(query: str, top_k: int = 2) -> str:
    """
    Retrieve relevant sections from the knowledge base.

    Uses simple keyword matching for lightweight retrieval.
    Returns concatenated relevant document sections.
    """
    documents = load_documents()
    query_tokens = simple_tokenize(query)

    # Score each document
    scored_docs: List[Tuple[float, str, str]] = []
    for doc_name, content in documents.items():
        doc_tokens = simple_tokenize(content)
        score = calculate_relevance(query_tokens, doc_tokens)
        scored_docs.append((score, doc_name, content))

    # Sort by score descending
    scored_docs.sort(key=lambda x: x[0], reverse=True)

    # Get top-k relevant documents
    relevant_docs = scored_docs[:top_k]

    # Build context string
    context_parts = []
    for score, doc_name, content in relevant_docs:
        if score > 0:
            context_parts.append(f"[Source: {doc_name}]\n{content}")

    return "\n\n---\n\n".join(context_parts) if context_parts else ""


def search_knowledge_base(query: str) -> dict:
    """
    Search the knowledge base and return structured results.

    Returns dict with context and source metadata.
    """
    documents = load_documents()
    query_tokens = simple_tokenize(query)

    results = []
    for doc_name, content in documents.items():
        doc_tokens = simple_tokenize(content)
        score = calculate_relevance(query_tokens, doc_tokens)
        if score > 0:
            results.append(
                {
                    "source": doc_name,
                    "score": round(score, 3),
                    "content": content[:500] + "..."
                    if len(content) > 500
                    else content,
                }
            )

    results.sort(key=lambda x: x["score"], reverse=True)

    return {
        "query": query,
        "results": results[:3],
        "total_matches": len(results),
    }
