"""
功能：知识库管理路由
作用：提供实验数据入库和检索的 API 端点
创建时间：2026-02-26
最后修改：2026-02-26
"""
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.experiment import KnowledgeEntry

router = APIRouter()


@router.post("/upload")
async def upload_knowledge(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await file.read()

    from app.services.knowledge_importer import import_experiment_excel

    try:
        entries = import_experiment_excel(content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {e}")

    saved = []
    for entry_data in entries:
        entry_id = str(uuid.uuid4())
        entry = KnowledgeEntry(
            id=entry_id,
            pathogen=entry_data.get("pathogen", ""),
            gene=entry_data.get("gene", ""),
            entry_type=entry_data.get("entry_type", "experiment_summary"),
            content=entry_data.get("content", ""),
        )
        db.add(entry)

        from app.services.rag_service import add_entry as rag_add

        rag_add(
            entry_id=entry_id,
            pathogen=entry_data.get("pathogen", ""),
            gene=entry_data.get("gene", ""),
            entry_type=entry_data.get("entry_type", "experiment_summary"),
            content=entry_data.get("content", ""),
        )
        saved.append(entry)

    db.commit()
    return {"data": {"uploaded_count": len(saved)}}


@router.post("/query")
def query_knowledge(body: dict, db: Session = Depends(get_db)):
    from app.services.rag_service import query_knowledge as rag_query

    results = rag_query(
        query_text=body.get("query", ""),
        pathogen=body.get("pathogen", ""),
        gene=body.get("gene", ""),
        top_k=body.get("top_k", 5),
    )
    return {"data": results}


@router.get("/entries")
def list_entries(db: Session = Depends(get_db)):
    entries = db.query(KnowledgeEntry).order_by(KnowledgeEntry.created_at.desc()).all()
    return {
        "data": [
            {
                "id": e.id,
                "pathogen": e.pathogen,
                "gene": e.gene,
                "entry_type": e.entry_type,
                "content": e.content[:200] + "..." if len(e.content) > 200 else e.content,
                "created_at": e.created_at.isoformat() if e.created_at else "",
            }
            for e in entries
        ]
    }


@router.delete("/entries/{entry_id}")
def delete_entry(entry_id: str, db: Session = Depends(get_db)):
    entry = db.query(KnowledgeEntry).filter(KnowledgeEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    db.delete(entry)
    db.commit()
    return {"data": None}
