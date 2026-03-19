"""
功能：序列管理路由
作用：提供 NCBI 序列下载、上传、预处理等 API 端点
创建时间：2026-02-26
最后修改：2026-02-26
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.models.sequence import Sequence
from app.services.pathogen_aliases import resolve_pathogen_name

router = APIRouter()


@router.get("/projects/{project_id}/sequences")
def list_sequences(project_id: str, db: Session = Depends(get_db)):
    seqs = (
        db.query(Sequence)
        .filter(Sequence.project_id == project_id)
        .order_by(Sequence.created_at.desc())
        .all()
    )
    return {
        "data": [
            {
                "id": s.id,
                "accession": s.accession,
                "organism": s.organism,
                "gene_name": s.gene_name,
                "sequence_length": s.sequence_length,
                "orientation": s.orientation,
                "is_valid": s.is_valid,
                "source": s.source,
            }
            for s in seqs
        ]
    }


@router.post("/projects/{project_id}/sequences/fetch")
def fetch_sequences(project_id: str, body: dict, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    pathogen = body.get("pathogen", project.pathogen_name)
    gene = body.get("gene", project.gene_name)
    max_results = body.get("max_results", 50)

    if not pathogen or not gene:
        raise HTTPException(status_code=400, detail="pathogen and gene are required")

    try:
        from app.services.ncbi_service import search_and_fetch
        fetched = search_and_fetch(pathogen, gene, max_results)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"NCBI fetch failed: {e}")

    if not fetched:
        _resolved_pathogen, was_mapped = resolve_pathogen_name(pathogen)
        if any("\u4e00" <= char <= "\u9fff" for char in pathogen) and not was_mapped:
            raise HTTPException(
                status_code=404,
                detail=(
                    f'暂不支持自动识别中文病原体名 "{pathogen}"。'
                    "请改用该病原体的标准英文学名后重试。"
                ),
            )
        raise HTTPException(
            status_code=404,
            detail=(
                f'NCBI 未找到 "{pathogen}" 的 "{gene}" 序列。'
                "请检查病原体/基因名称拼写；系统支持部分常见中文名，但更推荐标准学名。"
            ),
        )

    saved = []
    for item in fetched:
        seq = Sequence(
            project_id=project_id,
            accession=item.get("accession", ""),
            organism=item.get("organism", ""),
            gene_name=gene,
            description=item.get("description", ""),
            raw_sequence=item.get("sequence", ""),
            processed_sequence=item.get("sequence", ""),
            sequence_length=item.get("length", 0),
            source="ncbi",
        )
        db.add(seq)
        saved.append(seq)

    db.commit()

    return {
        "data": {
            "fetched_count": len(saved),
            "pathogen": pathogen,
            "gene": gene,
        }
    }


@router.post("/projects/{project_id}/sequences/preprocess")
def preprocess_sequences(project_id: str, body: dict, db: Session = Depends(get_db)):
    seqs = db.query(Sequence).filter(Sequence.project_id == project_id).all()
    if not seqs:
        raise HTTPException(
            status_code=422,
            detail="项目中暂无可预处理的序列，请先成功获取序列。",
        )

    seq_dicts = [
        {
            "id": s.id,
            "accession": s.accession,
            "organism": s.organism,
            "description": s.description,
            "sequence": s.raw_sequence,
            "length": len(s.raw_sequence),
            "orientation": "unknown",
        }
        for s in seqs
    ]

    from app.services.sequence_preprocessor import preprocess_sequences as preprocess

    result = preprocess(
        seq_dicts,
        min_length=body.get("min_length", 100),
        max_length=body.get("max_length", 5000),
        max_ambiguous_pct=body.get("max_ambiguous_pct", 0.05),
    )

    valid_ids = {s["id"] for s in result["valid_sequences"]}
    valid_map = {s["id"]: s for s in result["valid_sequences"]}

    for s in seqs:
        if s.id in valid_ids:
            info = valid_map[s.id]
            s.is_valid = True
            s.processed_sequence = info["sequence"]
            s.orientation = info.get("orientation", "forward")
        else:
            s.is_valid = False

    db.commit()

    return {"data": result["stats"]}
