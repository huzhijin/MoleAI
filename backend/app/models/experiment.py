"""
功能：实验与实验结果数据模型
作用：存储实验记录和 qPCR 结果数据
创建时间：2026-02-26
最后修改：2026-02-26
"""
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"))
    plate_layout_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("plate_layouts.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), default="")
    run_date: Mapped[str] = mapped_column(String(20), default="")
    protocol_notes: Mapped[str] = mapped_column(Text, default="")
    conclusion: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="experiments")
    plate_layout = relationship("PlateLayout", back_populates="experiments")
    results = relationship("ExperimentResult", back_populates="experiment", cascade="all, delete-orphan")


class ExperimentResult(Base):
    __tablename__ = "experiment_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    experiment_id: Mapped[str] = mapped_column(String(36), ForeignKey("experiments.id"))
    primer_set_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("primer_probe_sets.id"), nullable=True
    )
    well_position: Mapped[str] = mapped_column(String(5), default="")
    sample_name: Mapped[str] = mapped_column(String(255), default="")
    combination_name: Mapped[str] = mapped_column(String(100), default="")
    concentration: Mapped[str] = mapped_column(String(50), default="")
    ct_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_positive: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")

    experiment = relationship("Experiment", back_populates="results")
    primer_set = relationship("PrimerProbeSet", back_populates="experiment_results")


class KnowledgeEntry(Base):
    __tablename__ = "knowledge_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    entry_type: Mapped[str] = mapped_column(String(50), default="experiment_summary")
    pathogen: Mapped[str] = mapped_column(String(255), default="")
    gene: Mapped[str] = mapped_column(String(255), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
