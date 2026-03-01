"""
功能：96孔板布板路由
作用：提供实验布板方案的生成和管理 API 端点
创建时间：2026-02-26
最后修改：2026-02-26
"""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.plate_layout import PlateLayout
from app.models.primer_set import PrimerProbeSet
from app.models.project import Project

router = APIRouter()


@router.post("/projects/{project_id}/plates")
def create_plate_layout(project_id: str, body: dict, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    manual_combinations = body.get("manual_combinations", [])
    primer_set_ids = body.get("primer_set_ids", [])
    concentrations = body.get("concentrations", ["10^5", "10^6", "10^7", "10^8"])
    replicates = body.get("replicates", 1)

    if manual_combinations:
        combinations = [
            {
                "name": combo.get("name", f"Combo-{i+1}") if isinstance(combo, dict) else str(combo),
                "forward_primer": combo.get("forward_primer", "") if isinstance(combo, dict) else "",
                "reverse_primer": combo.get("reverse_primer", "") if isinstance(combo, dict) else "",
                "probe": combo.get("probe", "") if isinstance(combo, dict) else "",
            }
            for i, combo in enumerate(manual_combinations)
        ]
    else:
        primer_sets = (
            db.query(PrimerProbeSet)
            .filter(PrimerProbeSet.id.in_(primer_set_ids))
            .all()
            if primer_set_ids
            else db.query(PrimerProbeSet)
            .filter(PrimerProbeSet.project_id == project_id)
            .all()
        )

        if not primer_sets:
            raise HTTPException(
                status_code=422,
                detail={
                    "error": {
                        "code": "NO_PRIMER_SETS",
                        "message": "该项目下暂无引物组合, 请先在引物设计页面设计引物, 或使用手动输入模式",
                    }
                },
            )

        combinations = [
            {
                "name": ps.name or f"Set-{i+1}",
                "forward_primer": ps.forward_primer_seq,
                "reverse_primer": ps.reverse_primer_seq,
                "probe": ps.probe_seq,
            }
            for i, ps in enumerate(primer_sets)
        ]

    if not concentrations:
        raise HTTPException(
            status_code=422,
            detail={
                "error": {
                    "code": "NO_CONCENTRATIONS",
                    "message": "请至少选择一个浓度梯度",
                }
            },
        )

    from app.services.plate_generator import generate_plate_layout

    try:
        layout_result = generate_plate_layout(combinations, concentrations, replicates)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"error": {"code": "GENERATION_FAILED", "message": str(exc)}},
        ) from exc

    plate = PlateLayout(
        project_id=project_id,
        name=body.get("name", f"Plate Layout - {len(combinations)} combinations"),
        layout_json=json.dumps(layout_result, ensure_ascii=False),
        plate_type="96",
    )
    db.add(plate)
    db.commit()
    db.refresh(plate)

    return {
        "data": {
            "id": plate.id,
            "name": plate.name,
            "layout": layout_result,
            "created_at": plate.created_at.isoformat() if plate.created_at else "",
        }
    }


@router.get("/projects/{project_id}/plates")
def list_plates(project_id: str, db: Session = Depends(get_db)):
    plates = (
        db.query(PlateLayout)
        .filter(PlateLayout.project_id == project_id)
        .order_by(PlateLayout.created_at.desc())
        .all()
    )
    return {
        "data": [
            {
                "id": p.id,
                "name": p.name,
                "plate_type": p.plate_type,
                "created_at": p.created_at.isoformat() if p.created_at else "",
            }
            for p in plates
        ]
    }


@router.get("/plates/{plate_id}")
def get_plate(plate_id: str, db: Session = Depends(get_db)):
    plate = db.query(PlateLayout).filter(PlateLayout.id == plate_id).first()
    if not plate:
        raise HTTPException(status_code=404, detail="Plate not found")

    layout = json.loads(plate.layout_json) if plate.layout_json else {}
    return {
        "data": {
            "id": plate.id,
            "name": plate.name,
            "plate_type": plate.plate_type,
            "layout": layout,
            "created_at": plate.created_at.isoformat() if plate.created_at else "",
        }
    }
