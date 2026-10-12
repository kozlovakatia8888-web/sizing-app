"""Репозиторий базы знаний"""
import sqlite3
import re
from typing import List, Optional

from sizing_app.data.database import get_connection
from sizing_app.core.models import KnowledgeArticle


class KnowledgeRepository:
    def __init__(self):
        self.conn = get_connection()

    def _row(self, row) -> KnowledgeArticle:
        return KnowledgeArticle(
            id=row["id"],
            title=row["title"],
            category=row["category"] or "Общее",
            keywords=row["keywords"] or "",
            content=row["content"],
            source=row["source"] or "",
            priority=row["priority"] or 0,
            created_at=row["created_at"] or "",
            updated_at=row["updated_at"] or "",
        )

    # ---------------- CRUD ----------------
    def get_all(self) -> List[KnowledgeArticle]:
        rows = self.conn.execute(
            "SELECT * FROM knowledge_articles ORDER BY category, title"
        ).fetchall()
        return [self._row(r) for r in rows]

    def get_by_id(self, aid: int) -> Optional[KnowledgeArticle]:
        row = self.conn.execute(
            "SELECT * FROM knowledge_articles WHERE id = ?", (aid,)
        ).fetchone()
        return self._row(row) if row else None

    def get_categories(self) -> List[str]:
        rows = self.conn.execute(
            "SELECT DISTINCT category FROM knowledge_articles "
            "WHERE category IS NOT NULL ORDER BY category"
        ).fetchall()
        return [r[0] for r in rows]

    def count(self) -> int:
        return self.conn.execute(
            "SELECT COUNT(*) FROM knowledge_articles"
        ).fetchone()[0]

    def add(self, a: KnowledgeArticle) -> int:
        cur = self.conn.execute(
            """INSERT INTO knowledge_articles
               (title, category, keywords, content, source, priority)
               VALUES (?,?,?,?,?,?)""",
            (a.title, a.category, a.keywords, a.content, a.source, a.priority)
        )
        self.conn.commit()
        return cur.lastrowid

    def update(self, a: KnowledgeArticle) -> None:
        self.conn.execute(
            """UPDATE knowledge_articles
               SET title=?, category=?, keywords=?, content=?,
                   source=?, priority=?, updated_at=datetime('now')
               WHERE id=?""",
            (a.title, a.category, a.keywords, a.content,
             a.source, a.priority, a.id)
        )
        self.conn.commit()

    def delete(self, aid: int) -> None:
        self.conn.execute("DELETE FROM knowledge_articles WHERE id = ?", (aid,))
        self.conn.commit()

    def bulk_insert(self, articles: List[KnowledgeArticle]) -> int:
        """Массовая вставка. Пропускает дубликаты по title."""
        n = 0
        for a in articles:
            existing = self.conn.execute(
                "SELECT id FROM knowledge_articles WHERE title = ?",
                (a.title,)
            ).fetchone()
            if existing:
                continue
            self.add(a)
            n += 1
        return n

    # ---------------- ПОИСК ----------------
    def search(self, query: str, top_k: int = 3) -> List[KnowledgeArticle]:
        """
        Ищет релевантные статьи.
        Сначала пытается FTS5, если не вышло — LIKE.
        """
        query = (query or "").strip()
        if not query:
            return []

        # Попытка через FTS5
        try:
            # FTS5 требует escape кавычек
            safe_q = query.replace('"', '""')
            # Берём только первые 4-5 значимых слова
            words = re.findall(r"[а-яёa-z0-9]+", query.lower())
            if not words:
                return []
            fts_query = " OR ".join(words[:6])

            rows = self.conn.execute(
                """SELECT a.* FROM knowledge_articles a
                   JOIN knowledge_fts f ON a.id = f.rowid
                   WHERE knowledge_fts MATCH ?
                   ORDER BY a.priority DESC, rank
                   LIMIT ?""",
                (fts_query, top_k)
            ).fetchall()
            if rows:
                return [self._row(r) for r in rows]
        except sqlite3.OperationalError:
            # FTS5 недоступен — падаем в LIKE
            pass

        # Fallback — простой поиск по ключевым словам
        words = re.findall(r"[а-яёa-z0-9]+", query.lower())
        if not words:
            return []

        conditions = []
        params = []
        for w in words[:6]:
            conditions.append("(LOWER(title) LIKE ? OR LOWER(content) LIKE ? OR LOWER(keywords) LIKE ?)")
            like = f"%{w}%"
            params += [like, like, like]

        sql = f"""SELECT * FROM knowledge_articles
                  WHERE {' OR '.join(conditions)}
                  ORDER BY priority DESC
                  LIMIT ?"""
        params.append(top_k)
        rows = self.conn.execute(sql, params).fetchall()
        return [self._row(r) for r in rows]