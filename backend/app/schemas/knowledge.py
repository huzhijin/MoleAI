"""
功能：知识库条目 Pydantic 数据校验模型
作用：定义知识库条目的创建、更新、响应等 API 数据结构
创建时间：2026-02-26
最后修改：2026-02-26
"""
from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeEntryCreate(BaseModel):
    """创建知识库条目请求体"""

    project_id: str | None = Field(
        default=None, max_length=36, description="关联的项目 ID（可选）"
    )
    entry_type: str = Field(
        default="experiment_summary", max_length=50, description="条目类型"
    )
    pathogen: str = Field(default="", max_length=255, description="病原体名称")
    gene: str = Field(default="", max_length=255, description="基因名称")
    content: str = Field(default="", description="知识内容")


class KnowledgeEntryUpdate(BaseModel):
    """更新知识库条目请求体（所有字段可选）"""

    project_id: str | None = Field(default=None, max_length=36)
    entry_type: str | None = Field(default=None, max_length=50)
    pathogen: str | None = Field(default=None, max_length=255)
    gene: str | None = Field(default=None, max_length=255)
    content: str | None = Field(default=None)


class KnowledgeEntrySummary(BaseModel):
    """知识库条目列表摘要（用于列表接口，字段精简）"""

    id: str
    project_id: str | None
    entry_type: str
    pathogen: str
    gene: str
    created_at: datetime

    model_config = {"from_attributes": True}


class KnowledgeEntryResponse(BaseModel):
    """知识库条目详情响应（包含全部字段）"""

    id: str
    project_id: str | None
    entry_type: str
    pathogen: str
    gene: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
