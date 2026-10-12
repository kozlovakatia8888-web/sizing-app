"""Фасад над KnowledgeRepository."""
from sizing_app.data.knowledge_repo import KnowledgeRepository

_repo = None

def _get_repo() -> KnowledgeRepository:
    global _repo
    if _repo is None:
        _repo = KnowledgeRepository()
    return _repo

def find_relevant(query: str, top_k: int = 3):
    try:
        return _get_repo().search(query, top_k)
    except Exception:
        return []

def build_context_block(query: str) -> str:
    articles = find_relevant(query)
    if not articles:
        return ""
    parts = ["СПРАВОЧНАЯ ИНФОРМАЦИЯ (если релевантно вопросу — используй):"]
    for a in articles:
        parts.append(f"\n[{a.category} → {a.title}]\n{a.content}")
        if a.source:
            parts.append(f"Источник: {a.source}")
    return "\n".join(parts)