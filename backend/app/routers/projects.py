"""
功能：项目管理路由
作用：提供项目的 CRUD API 端点
创建时间：2026-02-26
最后修改：2026-02-26
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project

router = APIRouter()


@router.get("")
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return {
        "data": [
            {
                "id": p.id,
                "name": p.name,
                "pathogen_name": p.pathogen_name,
                "gene_name": p.gene_name,
                "description": p.description,
                "created_at": p.created_at.isoformat() if p.created_at else "",
            }
            for p in projects
        ]
    }


@router.post("")
def create_project(body: dict, db: Session = Depends(get_db)):
    project = Project(
        name=body.get("name", ""),
        pathogen_name=body.get("pathogen_name", ""),
        gene_name=body.get("gene_name", ""),
        description=body.get("description", ""),
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return {"data": _project_detail(project)}


@router.get("/{project_id}")
def get_project(project_id: str, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"data": _project_detail(project)}


@router.put("/{project_id}")
def update_project(project_id: str, body: dict, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    for field in ["name", "pathogen_name", "gene_name", "description"]:
        if field in body:
            setattr(project, field, body[field])
    project.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(project)
    return {"data": _project_detail(project)}


@router.delete("/{project_id}")
def delete_project(project_id: str, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()
    return {"data": None}


def _project_detail(project: Project) -> dict:
    return {
        "id": project.id,
        "name": project.name,
        "pathogen_name": project.pathogen_name,
        "gene_name": project.gene_name,
        "description": project.description,
        "created_at": project.created_at.isoformat() if project.created_at else "",
        "updated_at": project.updated_at.isoformat() if project.updated_at else "",
        "sequence_count": len(project.sequences) if project.sequences else 0,
        "primer_set_count": len(project.primer_sets) if project.primer_sets else 0,
    }
