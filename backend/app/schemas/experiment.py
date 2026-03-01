"""
功能：实验与实验结果 Pydantic 数据校验模型
作用：定义实验记录和 qPCR 结果的创建、更新、响应等 API 数据结构
创建时间：2026-02-26
最后修改：2026-02-26
"""
from datetime import datetime

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# ExperimentResult schemas
# ---------------------------------------------------------------------------


class ExperimentResultCreate(BaseModel):
    """创建实验结果请求体"""

    primer_set_id: str | None = Field(
        default=None, max_length=36, description="引物探针组合 ID"
    )
    well_position: str = Field(default="", max_length=5, description="孔位（如 A1, B3）")
    sample_name: str = Field(default="", max_length=255, description="样本名称")
    combination_name: str = Field(default="", max_length=100, description="组合名称")
    concentration: str = Field(default="", max_length=50, description="浓度")
    ct_value: float | None = Field(default=None, ge=0.0, description="Ct 值")
    is_positive: bool = Field(default=False, description="是否为阳性")
    notes: str = Field(default="", description="备注")


class ExperimentResultUpdate(BaseModel):
    """更新实验结果请求体（所有字段可选）"""

    primer_set_id: str | None = Field(default=None, max_length=36)
    well_position: str | None = Field(default=None, max_length=5)
    sample_name: str | None = Field(default=None, max_length=255)
    combination_name: str | None = Field(default=None, max_length=100)
    concentration: str | None = Field(default=None, max_length=50)
    ct_value: float | None = Field(default=None, ge=0.0)
    is_positive: bool | None = Field(default=None)
    notes: str | None = Field(default=None)


class ExperimentResultSummary(BaseModel):
    """实验结果列表摘要（用于列表接口，字段精简）"""

    id: str
    experiment_id: str
    primer_set_id: str | None
    well_position: str
    sample_name: str
    ct_value: float | None
    is_positive: bool

    model_config = {"from_attributes": True}


class ExperimentResultResponse(BaseModel):
    """实验结果详情响应（包含全部字段）"""

    id: str
    experiment_id: str
    primer_set_id: str | None
    well_position: str
    sample_name: str
    combination_name: str
    concentration: str
    ct_value: float | None
    is_positive: bool
    notes: str

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Experiment schemas
# ---------------------------------------------------------------------------


class ExperimentCreate(BaseModel):
    """创建实验请求体"""

    plate_layout_id: str | None = Field(
        default=None, max_length=36, description="孔板布局 ID"
    )
    name: str = Field(default="", max_length=255, description="实验名称")
    run_date: str = Field(default="", max_length=20, description="运行日期")
    protocol_notes: str = Field(default="", description="实验方案备注")
    conclusion: str = Field(default="", description="结论")
    results: list[ExperimentResultCreate] = Field(
        default_factory=list, description="实验结果列表（可随实验一起创建）"
    )


class ExperimentUpdate(BaseModel):
    """更新实验请求体（所有字段可选）"""

    plate_layout_id: str | None = Field(default=None, max_length=36)
    name: str | None = Field(default=None, max_length=255)
    run_date: str | None = Field(default=None, max_length=20)
    protocol_notes: str | None = Field(default=None)
    conclusion: str | None = Field(default=None)


class ExperimentSummary(BaseModel):
    """实验列表摘要（用于列表接口，字段精简）"""

    id: str
    project_id: str
    plate_layout_id: str | None
    name: str
    run_date: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ExperimentResponse(BaseModel):
    """实验详情响应（包含全部字段及嵌套结果）"""

    id: str
    project_id: str
    plate_layout_id: str | None
    name: str
    run_date: str
    protocol_notes: str
    conclusion: str
    created_at: datetime
    results: list[ExperimentResultResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}
