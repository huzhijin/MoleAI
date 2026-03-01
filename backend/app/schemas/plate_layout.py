"""
功能：96孔板布板 Pydantic 数据校验模型
作用：定义孔板布局的创建、更新、响应等 API 数据结构
创建时间：2026-02-26
最后修改：2026-02-26
"""
from datetime import datetime

from pydantic import BaseModel, Field


class PlateLayoutCreate(BaseModel):
    """创建孔板布局请求体"""

    name: str = Field(default="", max_length=255, description="布局方案名称")
    layout_json: str = Field(default="{}", description="布局 JSON 数据")
    plate_type: str = Field(default="96", max_length=10, description="孔板类型（96/384）")


class PlateLayoutUpdate(BaseModel):
    """更新孔板布局请求体（所有字段可选）"""

    name: str | None = Field(default=None, max_length=255, description="布局方案名称")
    layout_json: str | None = Field(default=None, description="布局 JSON 数据")
    plate_type: str | None = Field(default=None, max_length=10, description="孔板类型（96/384）")


class PlateLayoutSummary(BaseModel):
    """孔板布局列表摘要（用于列表接口，字段精简）"""

    id: str
    project_id: str
    name: str
    plate_type: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PlateLayoutResponse(BaseModel):
    """孔板布局详情响应（包含全部字段）"""

    id: str
    project_id: str
    name: str
    layout_json: str
    plate_type: str
    created_at: datetime

    model_config = {"from_attributes": True}
