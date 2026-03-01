"""
功能：项目数据模型
作用：定义项目表结构，作为所有实验数据的顶层容器
创建时间：2026-02-26
最后修改：2026-02-26
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255))
    pathogen_name: Mapped[str] = mapped_column(String(255), default="")
    gene_name: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    sequences = relationship("Sequence", back_populates="project", cascade="all, delete-orphan")
    primer_sets = relationship("PrimerProbeSet", back_populates="project", cascade="all, delete-orphan")
    plate_layouts = relationship("PlateLayout", back_populates="project", cascade="all, delete-orphan")
    experiments = relationship("Experiment", back_populates="project", cascade="all, delete-orphan")
