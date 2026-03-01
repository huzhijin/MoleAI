"""
功能：项目 Pydantic 数据校验模型
作用：定义项目的创建、更新、响应等 API 数据结构
创建时间：2026-02-26
最后修改：2026-02-26
"""
from datetime import datetime

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    """创建项目请求体"""

    name: str = Field(..., min_length=1, max_length=255, description="项目名称")
    pathogen_name: str = Field(default="", max_length=255, description="病原体名称")
    gene_name: str = Field(default="", max_length=255, description="基因名称")
    description: str = Field(default="", description="项目描述")


class ProjectUpdate(BaseModel):
    """更新项目请求体（所有字段可选）"""

    name: str | None = Field(default=None, min_length=1, max_length=255, description="项目名称")
    pathogen_name: str | None = Field(default=None, max_length=255, description="病原体名称")
    gene_name: str | None = Field(default=None, max_length=255, description="基因名称")
    description: str | None = Field(default=None, description="项目描述")


class ProjectSummary(BaseModel):
    """项目列表摘要（用于列表接口，字段精简）"""

    id: str
    name: str
    pathogen_name: str
    gene_name: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectResponse(BaseModel):
    """项目详情响应（包含全部字段）"""

    id: str
    name: str
    pathogen_name: str
    gene_name: str
    description: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
