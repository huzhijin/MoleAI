"""
功能：实验管理与结果分析路由
作用：提供实验记录的 CRUD 和结果数据上传分析 API 端点
创建时间：2026-02-26
最后修改：2026-02-26
"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.experiment import Experiment, ExperimentResult
from app.models.project import Project

router = APIRouter()


@router.post("/projects/{project_id}/experiments")
def create_experiment(project_id: str, body: dict, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    exp = Experiment(
        project_id=project_id,
        name=body.get("name", ""),
        run_date=body.get("run_date", ""),
        protocol_notes=body.get("protocol_notes", ""),
        plate_layout_id=body.get("plate_layout_id"),
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return {"data": _experiment_detail(exp)}


@router.get("/projects/{project_id}/experiments")
def list_experiments(project_id: str, db: Session = Depends(get_db)):
    exps = (
        db.query(Experiment)
        .filter(Experiment.project_id == project_id)
        .order_by(Experiment.created_at.desc())
        .all()
    )
    return {"data": [_experiment_detail(e) for e in exps]}


@router.post("/experiments/{experiment_id}/results/upload")
async def upload_results(
    experiment_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    content = await file.read()

    from app.services.result_analyzer import parse_experiment_excel

    try:
        parsed = parse_experiment_excel(content, filename=file.filename or "")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {e}")

    for item in parsed:
        result = ExperimentResult(
            experiment_id=experiment_id,
            combination_name=item.get("combination_name", ""),
            concentration=item.get("concentration", ""),
            ct_value=item.get("ct_value"),
            sample_name=item.get("sample_name", ""),
            well_position=item.get("well_position", ""),
            is_positive=item.get("ct_value") is not None and item.get("ct_value", 99) < 35,
        )
        db.add(result)

    db.commit()
    return {"data": {"uploaded_count": len(parsed)}}


@router.get("/experiments/{experiment_id}/analysis")
def analyze_experiment(experiment_id: str, db: Session = Depends(get_db)):
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    results = db.query(ExperimentResult).filter(
        ExperimentResult.experiment_id == experiment_id
    ).all()

    result_dicts = [
        {
            "combination_name": r.combination_name,
            "concentration": r.concentration,
            "ct_value": r.ct_value,
        }
        for r in results
    ]

    from app.services.result_analyzer import analyze_ct_results

    analysis = analyze_ct_results(result_dicts)
    return {"data": analysis}


@router.get("/experiments/{experiment_id}/results")
def list_results(experiment_id: str, db: Session = Depends(get_db)):
    results = (
        db.query(ExperimentResult)
        .filter(ExperimentResult.experiment_id == experiment_id)
        .all()
    )
    return {
        "data": [
            {
                "id": r.id,
                "well_position": r.well_position,
                "combination_name": r.combination_name,
                "concentration": r.concentration,
                "ct_value": r.ct_value,
                "is_positive": r.is_positive,
                "sample_name": r.sample_name,
            }
            for r in results
        ]
    }


def _experiment_detail(exp: Experiment) -> dict:
    return {
        "id": exp.id,
        "project_id": exp.project_id,
        "name": exp.name,
        "run_date": exp.run_date,
        "protocol_notes": exp.protocol_notes,
        "conclusion": exp.conclusion,
        "plate_layout_id": exp.plate_layout_id,
        "result_count": len(exp.results) if exp.results else 0,
        "created_at": exp.created_at.isoformat() if exp.created_at else "",
    }
