"""
功能：引物探针组合数据模型
作用：存储 AI 设计或用户配置的引物探针组合及其参数
创建时间：2026-02-26
最后修改：2026-02-26
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PrimerProbeSet(Base):
    __tablename__ = "primer_probe_sets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"))
    name: Mapped[str] = mapped_column(String(100), default="")

    forward_primer_name: Mapped[str] = mapped_column(String(100), default="")
    forward_primer_seq: Mapped[str] = mapped_column(String(100), default="")
    forward_primer_tm: Mapped[float] = mapped_column(Float, default=0.0)
    forward_primer_gc: Mapped[float] = mapped_column(Float, default=0.0)
    forward_primer_length: Mapped[int] = mapped_column(Integer, default=0)

    reverse_primer_name: Mapped[str] = mapped_column(String(100), default="")
    reverse_primer_seq: Mapped[str] = mapped_column(String(100), default="")
    reverse_primer_tm: Mapped[float] = mapped_column(Float, default=0.0)
    reverse_primer_gc: Mapped[float] = mapped_column(Float, default=0.0)
    reverse_primer_length: Mapped[int] = mapped_column(Integer, default=0)

    probe_name: Mapped[str] = mapped_column(String(100), default="")
    probe_seq: Mapped[str] = mapped_column(String(100), default="")
    probe_tm: Mapped[float] = mapped_column(Float, default=0.0)
    probe_gc: Mapped[float] = mapped_column(Float, default=0.0)
    probe_length: Mapped[int] = mapped_column(Integer, default=0)
    probe_label: Mapped[str] = mapped_column(String(20), default="")

    amplicon_length: Mapped[int] = mapped_column(Integer, default=0)
    design_rationale: Mapped[str] = mapped_column(Text, default="")
    score: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(20), default="recommended")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="primer_sets")
    experiment_results = relationship("ExperimentResult", back_populates="primer_set")
