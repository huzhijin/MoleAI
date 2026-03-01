"""
功能：引物探针设计路由
作用：提供 AI 引探设计和管理的 API 端点
创建时间：2026-02-26
最后修改：2026-02-27
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.database import get_db
from app.models.primer_set import PrimerProbeSet
from app.models.project import Project
from app.models.sequence import Sequence

router = APIRouter()


@router.post("/projects/{project_id}/design")
async def design_primers(project_id: str, body: dict, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    sequences = (
        db.query(Sequence)
        .filter(Sequence.project_id == project_id, Sequence.is_valid == True)
        .all()
    )

    seq_dicts = [
        {
            "accession": s.accession,
            "sequence": s.processed_sequence or s.raw_sequence,
            "length": s.sequence_length,
        }
        for s in sequences
    ]

    from app.services.primer_designer import design_primers as run_design
    from app.services.rag_service import build_rag_context

    knowledge_context = build_rag_context(
        pathogen=project.pathogen_name,
        gene=project.gene_name,
    )

    params = {
        "amplicon_min": body.get("amplicon_min", 80),
        "amplicon_max": body.get("amplicon_max", 200),
        "tm_min": body.get("tm_min", 55.0),
        "tm_max": body.get("tm_max", 65.0),
        "probe_label": body.get("probe_label", "CY5"),
        "num_sets": body.get("num_sets", 5),
    }

    try:
        designs = await run_design(
            pathogen=project.pathogen_name,
            gene=project.gene_name,
            sequences=seq_dicts,
            knowledge_context=knowledge_context,
            params=params,
        )
    except Exception as e:
        logger.exception("Primer design failed for project %s", project_id)
        raise HTTPException(status_code=500, detail=f"Design failed: {e}")

    saved = []
    for d in designs:
        ps = PrimerProbeSet(
            project_id=project_id,
            name=d.get("name", ""),
            forward_primer_name=d.get("forward_primer_name", ""),
            forward_primer_seq=d.get("forward_primer_seq", ""),
            forward_primer_tm=d.get("forward_primer_tm", 0.0),
            forward_primer_gc=d.get("forward_primer_gc", 0.0),
            forward_primer_length=len(d.get("forward_primer_seq", "")),
            reverse_primer_name=d.get("reverse_primer_name", ""),
            reverse_primer_seq=d.get("reverse_primer_seq", ""),
            reverse_primer_tm=d.get("reverse_primer_tm", 0.0),
            reverse_primer_gc=d.get("reverse_primer_gc", 0.0),
            reverse_primer_length=len(d.get("reverse_primer_seq", "")),
            probe_name=d.get("probe_name", ""),
            probe_seq=d.get("probe_seq", ""),
            probe_tm=d.get("probe_tm", 0.0),
            probe_gc=d.get("probe_gc", 0.0),
            probe_length=len(d.get("probe_seq", "")),
            probe_label=d.get("probe_label", params["probe_label"]),
            amplicon_length=d.get("amplicon_length", 0),
            design_rationale=d.get("design_rationale", ""),
            score=d.get("score", 0.0),
            status="recommended",
        )
        db.add(ps)
        saved.append(ps)

    db.commit()
    for ps in saved:
        db.refresh(ps)

    return {
        "data": [_primer_set_detail(ps) for ps in saved]
    }


@router.get("/projects/{project_id}/primer-sets")
def list_primer_sets(project_id: str, db: Session = Depends(get_db)):
    sets = (
        db.query(PrimerProbeSet)
        .filter(PrimerProbeSet.project_id == project_id)
        .order_by(PrimerProbeSet.score.desc())
        .all()
    )
    return {"data": [_primer_set_detail(ps) for ps in sets]}


@router.patch("/primer-sets/{set_id}")
def update_primer_set_status(set_id: str, body: dict, db: Session = Depends(get_db)):
    ps = db.query(PrimerProbeSet).filter(PrimerProbeSet.id == set_id).first()
    if not ps:
        raise HTTPException(status_code=404, detail="Primer set not found")

    if "status" in body:
        ps.status = body["status"]
    db.commit()
    db.refresh(ps)
    return {"data": _primer_set_detail(ps)}


def _primer_set_detail(ps: PrimerProbeSet) -> dict:
    return {
        "id": ps.id,
        "project_id": ps.project_id,
        "name": ps.name,
        "forward_primer": {
            "name": ps.forward_primer_name,
            "sequence": ps.forward_primer_seq,
            "tm": ps.forward_primer_tm,
            "gc": ps.forward_primer_gc,
            "length": ps.forward_primer_length,
        },
        "reverse_primer": {
            "name": ps.reverse_primer_name,
            "sequence": ps.reverse_primer_seq,
            "tm": ps.reverse_primer_tm,
            "gc": ps.reverse_primer_gc,
            "length": ps.reverse_primer_length,
        },
        "probe": {
            "name": ps.probe_name,
            "sequence": ps.probe_seq,
            "tm": ps.probe_tm,
            "gc": ps.probe_gc,
            "length": ps.probe_length,
            "label": ps.probe_label,
        },
        "amplicon_length": ps.amplicon_length,
        "design_rationale": ps.design_rationale,
        "score": ps.score,
        "status": ps.status,
        "created_at": ps.created_at.isoformat() if ps.created_at else "",
    }
