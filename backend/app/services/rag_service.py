"""
功能：知识库检索服务
作用：基于 SQLite FTS5 全文检索实现 RAG 知识库的存储和查询
创建时间：2026-02-26
最后修改：2026-02-26
"""
import sqlite3
from pathlib import Path

from app.config import settings

DB_PATH = Path("data/knowledge.db")


def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(
            entry_id, pathogen, gene, entry_type, content,
            tokenize='unicode61'
        )
        """
    )
    return conn


def add_entry(
    entry_id: str,
    pathogen: str,
    gene: str,
    entry_type: str,
    content: str,
) -> None:
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT INTO knowledge_fts(entry_id, pathogen, gene, entry_type, content) VALUES(?,?,?,?,?)",
            (entry_id, pathogen, gene, entry_type, content),
        )
        conn.commit()
    finally:
        conn.close()


def query_knowledge(
    query_text: str,
    pathogen: str = "",
    gene: str = "",
    top_k: int = 5,
) -> list[dict]:
    conn = _get_conn()
    try:
        where_parts = []
        params: list[str] = []

        if query_text.strip():
            where_parts.append("knowledge_fts MATCH ?")
            params.append(query_text)

        if pathogen:
            where_parts.append("pathogen = ?")
            params.append(pathogen)

        if gene:
            where_parts.append("gene = ?")
            params.append(gene)

        if not where_parts:
            return []

        where_clause = " AND ".join(where_parts)
        sql = f"""
            SELECT entry_id, pathogen, gene, entry_type, content,
                   rank
            FROM knowledge_fts
            WHERE {where_clause}
            ORDER BY rank
            LIMIT ?
        """
        params.append(str(top_k))

        cursor = conn.execute(sql, params)
        rows = cursor.fetchall()

        return [
            {
                "entry_id": row[0],
                "pathogen": row[1],
                "gene": row[2],
                "entry_type": row[3],
                "content": row[4],
                "score": row[5],
            }
            for row in rows
        ]
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()


def build_rag_context(pathogen: str, gene: str) -> str:
    results = query_knowledge(
        query_text=f"{pathogen} {gene}",
        pathogen="",
        gene="",
        top_k=5,
    )

    if not results:
        return ""

    context_parts = ["Historical experiment data for reference:"]
    for i, entry in enumerate(results, 1):
        context_parts.append(f"\n--- Reference {i} ({entry['entry_type']}) ---")
        context_parts.append(entry["content"])

    return "\n".join(context_parts)


def ingest_experiment_summary(
    entry_id: str,
    pathogen: str,
    gene: str,
    experiment_name: str,
    conclusion: str,
    results_summary: str,
) -> None:
    content = (
        f"Experiment: {experiment_name}\n"
        f"Pathogen: {pathogen}\n"
        f"Gene: {gene}\n"
        f"Results: {results_summary}\n"
        f"Conclusion: {conclusion}"
    )
    add_entry(
        entry_id=entry_id,
        pathogen=pathogen,
        gene=gene,
        entry_type="experiment_summary",
        content=content,
    )
