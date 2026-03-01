"""
功能：96孔板布板数据模型
作用：存储实验的96孔板排列方案
创建时间：2026-02-26
最后修改：2026-02-26
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PlateLayout(Base):
    __tablename__ = "plate_layouts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"))
    name: Mapped[str] = mapped_column(String(255), default="")
    layout_json: Mapped[str] = mapped_column(Text, default="{}")
    plate_type: Mapped[str] = mapped_column(String(10), default="96")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="plate_layouts")
    experiments = relationship("Experiment", back_populates="plate_layout")
