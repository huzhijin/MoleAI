"""
功能：引物探针组合 Pydantic 数据校验模型
作用：定义引物探针组合的创建、设计请求、响应等 API 数据结构
创建时间：2026-02-26
最后修改：2026-02-26
"""
from datetime import datetime

from pydantic import BaseModel, Field


class PrimerProbeSetCreate(BaseModel):
    """创建引物探针组合请求体"""

    name: str = Field(default="", max_length=100, description="组合名称")
    forward_primer_name: str = Field(default="", max_length=100, description="正向引物名称")
    forward_primer_seq: str = Field(default="", max_length=100, description="正向引物序列")
    forward_primer_tm: float = Field(default=0.0, ge=0.0, description="正向引物 Tm 值")
    forward_primer_gc: float = Field(default=0.0, ge=0.0, le=100.0, description="正向引物 GC 含量")
    forward_primer_length: int = Field(default=0, ge=0, description="正向引物长度")
    reverse_primer_name: str = Field(default="", max_length=100, description="反向引物名称")
    reverse_primer_seq: str = Field(default="", max_length=100, description="反向引物序列")
    reverse_primer_tm: float = Field(default=0.0, ge=0.0, description="反向引物 Tm 值")
    reverse_primer_gc: float = Field(default=0.0, ge=0.0, le=100.0, description="反向引物 GC 含量")
    reverse_primer_length: int = Field(default=0, ge=0, description="反向引物长度")
    probe_name: str = Field(default="", max_length=100, description="探针名称")
    probe_seq: str = Field(default="", max_length=100, description="探针序列")
    probe_tm: float = Field(default=0.0, ge=0.0, description="探针 Tm 值")
    probe_gc: float = Field(default=0.0, ge=0.0, le=100.0, description="探针 GC 含量")
    probe_length: int = Field(default=0, ge=0, description="探针长度")
    probe_label: str = Field(default="", max_length=20, description="探针标记（如 CY5, FAM）")
    amplicon_length: int = Field(default=0, ge=0, description="扩增子长度")
    design_rationale: str = Field(default="", description="设计原理说明")
    score: float = Field(default=0.0, ge=0.0, description="综合评分")
    status: str = Field(default="recommended", max_length=20, description="状态")


class PrimerProbeSetUpdate(BaseModel):
    """更新引物探针组合请求体（所有字段可选）"""

    name: str | None = Field(default=None, max_length=100, description="组合名称")
    forward_primer_name: str | None = Field(default=None, max_length=100)
    forward_primer_seq: str | None = Field(default=None, max_length=100)
    forward_primer_tm: float | None = Field(default=None, ge=0.0)
    forward_primer_gc: float | None = Field(default=None, ge=0.0, le=100.0)
    forward_primer_length: int | None = Field(default=None, ge=0)
    reverse_primer_name: str | None = Field(default=None, max_length=100)
    reverse_primer_seq: str | None = Field(default=None, max_length=100)
    reverse_primer_tm: float | None = Field(default=None, ge=0.0)
    reverse_primer_gc: float | None = Field(default=None, ge=0.0, le=100.0)
    reverse_primer_length: int | None = Field(default=None, ge=0)
    probe_name: str | None = Field(default=None, max_length=100)
    probe_seq: str | None = Field(default=None, max_length=100)
    probe_tm: float | None = Field(default=None, ge=0.0)
    probe_gc: float | None = Field(default=None, ge=0.0, le=100.0)
    probe_length: int | None = Field(default=None, ge=0)
    probe_label: str | None = Field(default=None, max_length=20)
    amplicon_length: int | None = Field(default=None, ge=0)
    design_rationale: str | None = Field(default=None)
    score: float | None = Field(default=None, ge=0.0)
    status: str | None = Field(default=None, max_length=20)


class PrimerProbeSetSummary(BaseModel):
    """引物探针组合列表摘要（用于列表接口，字段精简）"""

    id: str
    project_id: str
    name: str
    forward_primer_seq: str
    reverse_primer_seq: str
    probe_seq: str
    amplicon_length: int
    score: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PrimerProbeSetResponse(BaseModel):
    """引物探针组合详情响应（包含全部字段）"""

    id: str
    project_id: str
    name: str
    forward_primer_name: str
    forward_primer_seq: str
    forward_primer_tm: float
    forward_primer_gc: float
    forward_primer_length: int
    reverse_primer_name: str
    reverse_primer_seq: str
    reverse_primer_tm: float
    reverse_primer_gc: float
    reverse_primer_length: int
    probe_name: str
    probe_seq: str
    probe_tm: float
    probe_gc: float
    probe_length: int
    probe_label: str
    amplicon_length: int
    design_rationale: str
    score: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DesignRequest(BaseModel):
    """AI 引物设计请求体"""

    amplicon_min: int = Field(default=80, ge=50, le=500, description="扩增子最小长度")
    amplicon_max: int = Field(default=200, ge=80, le=1000, description="扩增子最大长度")
    tm_min: float = Field(default=55.0, ge=40.0, le=80.0, description="Tm 最低值")
    tm_max: float = Field(default=65.0, ge=40.0, le=80.0, description="Tm 最高值")
    probe_label: str = Field(default="CY5", max_length=20, description="探针荧光标记")
    num_sets: int = Field(default=5, ge=1, le=20, description="设计组数")
