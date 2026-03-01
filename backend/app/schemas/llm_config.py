"""
功能：LLM 配置数据校验模型
作用：定义 LLM 供应商配置的请求和响应格式
创建时间：2026-02-26
最后修改：2026-02-26
"""
from pydantic import BaseModel


class LlmConfigCreate(BaseModel):
    name: str
    provider: str = "openai_compatible"
    base_url: str
    api_key: str
    model_name: str


class LlmConfigUpdate(BaseModel):
    name: str | None = None
    provider: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    model_name: str | None = None
    is_active: bool | None = None


class LlmConfigResponse(BaseModel):
    id: str
    name: str
    provider: str
    base_url: str
    api_key_preview: str
    model_name: str
    is_active: bool
    created_at: str
    updated_at: str


class LlmConfigTestRequest(BaseModel):
    provider: str = "openai_compatible"
    base_url: str
    api_key: str
    model_name: str


class LlmConfigTestResponse(BaseModel):
    success: bool
    message: str
    response_preview: str = ""


class LlmPresetResponse(BaseModel):
    name: str
    provider: str
    base_url: str
    models: list[str]
    description: str
    free_tier: bool
