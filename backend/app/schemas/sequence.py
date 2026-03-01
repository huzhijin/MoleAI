"""
功能：核酸序列 Pydantic 数据校验模型
作用：定义序列的创建、查询、NCBI 拉取请求等 API 数据结构
创建时间：2026-02-26
最后修改：2026-02-26
"""
from datetime import datetime

from pydantic import BaseModel, Field


class SequenceCreate(BaseModel):
    """创建序列请求体"""

    accession: str = Field(default="", max_length=50, description="GenBank 登录号")
    organism: str = Field(default="", max_length=255, description="物种名称")
    gene_name: str = Field(default="", max_length=255, description="基因名称")
    description: str = Field(default="", description="序列描述")
    raw_sequence: str = Field(default="", description="原始核酸序列")
    processed_sequence: str = Field(default="", description="处理后的核酸序列")
    sequence_length: int = Field(default=0, ge=0, description="序列长度")
    orientation: str = Field(default="forward", max_length=20, description="序列方向")
    source: str = Field(default="ncbi", max_length=20, description="来源（ncbi/manual）")
    is_valid: bool = Field(default=True, description="序列是否有效")


class SequenceUpdate(BaseModel):
    """更新序列请求体（所有字段可选）"""

    accession: str | None = Field(default=None, max_length=50, description="GenBank 登录号")
    organism: str | None = Field(default=None, max_length=255, description="物种名称")
    gene_name: str | None = Field(default=None, max_length=255, description="基因名称")
    description: str | None = Field(default=None, description="序列描述")
    raw_sequence: str | None = Field(default=None, description="原始核酸序列")
    processed_sequence: str | None = Field(default=None, description="处理后的核酸序列")
    sequence_length: int | None = Field(default=None, ge=0, description="序列长度")
    orientation: str | None = Field(default=None, max_length=20, description="序列方向")
    source: str | None = Field(default=None, max_length=20, description="来源（ncbi/manual）")
    is_valid: bool | None = Field(default=None, description="序列是否有效")


class SequenceSummary(BaseModel):
    """序列列表摘要（用于列表接口，字段精简）"""

    id: str
    project_id: str
    accession: str
    organism: str
    gene_name: str
    sequence_length: int
    orientation: str
    source: str
    is_valid: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SequenceResponse(BaseModel):
    """序列详情响应（包含全部字段）"""

    id: str
    project_id: str
    accession: str
    organism: str
    gene_name: str
    description: str
    raw_sequence: str
    processed_sequence: str
    sequence_length: int
    orientation: str
    source: str
    is_valid: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SequenceFetchRequest(BaseModel):
    """从 NCBI 拉取序列的请求体"""

    pathogen: str = Field(..., min_length=1, description="病原体名称")
    gene: str = Field(..., min_length=1, description="基因名称")
    max_results: int = Field(default=50, ge=1, le=500, description="最大返回条数")
