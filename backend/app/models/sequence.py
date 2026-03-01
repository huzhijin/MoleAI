"""
功能：核酸序列数据模型
作用：存储从 NCBI 下载或用户上传的核酸序列
创建时间：2026-02-26
最后修改：2026-02-26
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Sequence(Base):
    __tablename__ = "sequences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"))
    accession: Mapped[str] = mapped_column(String(50), default="")
    organism: Mapped[str] = mapped_column(String(255), default="")
    gene_name: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    raw_sequence: Mapped[str] = mapped_column(Text, default="")
    processed_sequence: Mapped[str] = mapped_column(Text, default="")
    sequence_length: Mapped[int] = mapped_column(Integer, default=0)
    orientation: Mapped[str] = mapped_column(String(20), default="forward")
    source: Mapped[str] = mapped_column(String(20), default="ncbi")
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="sequences")
