"""
功能：LLM 配置管理路由
作用：提供 LLM 供应商配置的 CRUD、预设列表和连通性测试 API
创建时间：2026-02-26
最后修改：2026-02-26
"""
import logging
from typing import Final

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.llm_config import LlmConfig
from app.schemas.llm_config import (
    LlmConfigCreate,
    LlmConfigResponse,
    LlmConfigTestRequest,
    LlmConfigTestResponse,
    LlmConfigUpdate,
    LlmPresetResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()

API_KEY_PREVIEW_KEEP: Final[int] = 8
API_KEY_MASK: Final[str] = "****"

PRESETS: Final[list[dict[str, object]]] = [
    {
        "name": "DeepSeek",
        "provider": "openai_compatible",
        "base_url": "https://api.deepseek.com/v1",
        "models": [
            "deepseek-chat",
            "deepseek-reasoner",
        ],
        "description": "DeepSeek - 性价比高, 推理能力强",
        "free_tier": False,
    },
    {
        "name": "Moonshot Kimi",
        "provider": "openai_compatible",
        "base_url": "https://api.moonshot.cn/v1",
        "models": [
            "kimi-latest",
            "moonshot-v1-128k",
            "moonshot-v1-32k",
            "moonshot-v1-8k",
        ],
        "description": "月之暗面 Kimi - 长上下文, 支持联网搜索",
        "free_tier": True,
        "allow_custom_model": True,
    },
    {
        "name": "Tongyi Qwen (Aliyun)",
        "provider": "openai_compatible",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "models": [
            "qwen-max",
            "qwen-plus",
            "qwen-turbo",
            "qwen-long",
            "qwen3-235b-a22b",
            "qwen3-32b",
        ],
        "description": "阿里通义千问 - 有免费额度",
        "free_tier": True,
        "allow_custom_model": True,
    },
    {
        "name": "Zhipu GLM (Tsinghua)",
        "provider": "openai_compatible",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "models": [
            "glm-4-plus",
            "glm-4",
            "glm-4-flash",
            "glm-4-long",
        ],
        "description": "智谱 GLM-4 - 有免费额度",
        "free_tier": True,
        "allow_custom_model": True,
    },
    {
        "name": "Doubao (ByteDance)",
        "provider": "openai_compatible",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "models": [
            "doubao-pro-256k",
            "doubao-pro-32k",
            "doubao-lite-32k",
            "doubao-1.5-pro-256k",
        ],
        "description": "字节豆包 - 火山引擎",
        "free_tier": False,
        "allow_custom_model": True,
    },
    {
        "name": "SiliconFlow",
        "provider": "openai_compatible",
        "base_url": "https://api.siliconflow.cn/v1",
        "models": [
            "deepseek-ai/DeepSeek-V3",
            "deepseek-ai/DeepSeek-R1",
            "Qwen/Qwen3-235B-A22B",
            "Qwen/Qwen2.5-72B-Instruct",
            "THUDM/GLM-4-9B-Chat",
        ],
        "description": "硅基流动 - 聚合多模型, 有免费额度",
        "free_tier": True,
        "allow_custom_model": True,
    },
    {
        "name": "OpenAI",
        "provider": "openai_compatible",
        "base_url": "https://api.openai.com/v1",
        "models": [
            "gpt-4.1",
            "gpt-4.1-mini",
            "gpt-4.1-nano",
            "gpt-4o",
            "gpt-4o-mini",
            "o3",
            "o3-mini",
            "o4-mini",
        ],
        "description": "OpenAI GPT / o 系列",
        "free_tier": False,
        "allow_custom_model": True,
    },
    {
        "name": "Anthropic Claude",
        "provider": "anthropic",
        "base_url": "",
        "models": [
            "claude-opus-4-20250514",
            "claude-sonnet-4-20250514",
            "claude-haiku-4-5-20251001",
        ],
        "description": "Anthropic Claude 系列",
        "free_tier": False,
        "allow_custom_model": True,
    },
    {
        "name": "Google Gemini",
        "provider": "openai_compatible",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "models": [
            "gemini-2.5-pro",
            "gemini-2.5-flash",
            "gemini-2.0-flash",
        ],
        "description": "Google Gemini - OpenAI 兼容接口",
        "free_tier": True,
        "allow_custom_model": True,
    },
    {
        "name": "Baichuan",
        "provider": "openai_compatible",
        "base_url": "https://api.baichuan-ai.com/v1",
        "models": [
            "Baichuan4-Turbo",
            "Baichuan4-Air",
            "Baichuan3-Turbo",
        ],
        "description": "百川智能",
        "free_tier": False,
        "allow_custom_model": True,
    },
    {
        "name": "Stepfun",
        "provider": "openai_compatible",
        "base_url": "https://api.stepfun.com/v1",
        "models": [
            "step-2-16k",
            "step-1-200k",
            "step-1-32k",
        ],
        "description": "阶跃星辰",
        "free_tier": False,
        "allow_custom_model": True,
    },
    {
        "name": "MiniMax",
        "provider": "openai_compatible",
        "base_url": "https://api.minimax.chat/v1",
        "models": [
            "MiniMax-Text-01",
            "abab6.5s-chat",
            "abab6-chat",
        ],
        "description": "MiniMax",
        "free_tier": False,
        "allow_custom_model": True,
    },
    {
        "name": "Ollama (Local)",
        "provider": "openai_compatible",
        "base_url": "http://localhost:11434/v1",
        "models": [
            "qwen3:32b",
            "qwen2.5:72b",
            "llama3.3:70b",
            "deepseek-r1:32b",
            "gemma3:27b",
        ],
        "description": "Ollama 本地部署 - 免费, 需本地安装",
        "free_tier": True,
        "allow_custom_model": True,
    },
    {
        "name": "Custom OpenAI-Compatible",
        "provider": "openai_compatible",
        "base_url": "",
        "models": [],
        "description": "自定义 OpenAI 兼容接口 (vLLM, TGI, LiteLLM 等)",
        "free_tier": False,
        "allow_custom_model": True,
    },
]


def _mask_api_key(key: str) -> str:
    """遮蔽 API Key，只保留前后各几位"""
    if not key or len(key) <= API_KEY_PREVIEW_KEEP:
        return API_KEY_MASK
    keep = API_KEY_PREVIEW_KEEP // 2
    return f"{key[:keep]}{API_KEY_MASK}{key[-keep:]}"


def _to_response(config: LlmConfig) -> dict[str, object]:
    return {
        "id": config.id,
        "name": config.name,
        "provider": config.provider,
        "base_url": config.base_url,
        "api_key_preview": _mask_api_key(config.api_key),
        "model_name": config.model_name,
        "is_active": config.is_active,
        "created_at": config.created_at.isoformat() if config.created_at else "",
        "updated_at": config.updated_at.isoformat() if config.updated_at else "",
    }


@router.get("/presets")
def list_presets():
    """获取内置 LLM 供应商预设列表"""
    return {"data": PRESETS}


@router.get("/configs")
def list_configs(db: Session = Depends(get_db)):
    """获取所有已保存的 LLM 配置"""
    configs = db.query(LlmConfig).order_by(LlmConfig.created_at.desc()).all()
    return {"data": [_to_response(c) for c in configs]}


@router.get("/configs/active")
def get_active_config(db: Session = Depends(get_db)):
    """获取当前激活的 LLM 配置"""
    config = db.query(LlmConfig).filter(LlmConfig.is_active == True).first()
    if not config:
        return {"data": None}
    return {"data": _to_response(config)}


@router.post("/configs")
def create_config(body: LlmConfigCreate, db: Session = Depends(get_db)):
    """创建新的 LLM 配置"""
    existing_active = db.query(LlmConfig).filter(LlmConfig.is_active == True).first()
    is_first = existing_active is None

    config = LlmConfig(
        name=body.name,
        provider=body.provider,
        base_url=body.base_url,
        api_key=body.api_key,
        model_name=body.model_name,
        is_active=is_first,
    )
    db.add(config)
    db.commit()
    db.refresh(config)
    return {"data": _to_response(config)}


@router.put("/configs/{config_id}")
def update_config(config_id: str, body: LlmConfigUpdate, db: Session = Depends(get_db)):
    """更新 LLM 配置"""
    config = db.query(LlmConfig).filter(LlmConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="LLM config not found")

    if body.name is not None:
        config.name = body.name
    if body.provider is not None:
        config.provider = body.provider
    if body.base_url is not None:
        config.base_url = body.base_url
    if body.api_key is not None:
        config.api_key = body.api_key
    if body.model_name is not None:
        config.model_name = body.model_name
    if body.is_active is not None and body.is_active:
        db.query(LlmConfig).filter(LlmConfig.id != config_id).update(
            {"is_active": False}
        )
        config.is_active = True

    db.commit()
    db.refresh(config)
    return {"data": _to_response(config)}


@router.delete("/configs/{config_id}")
def delete_config(config_id: str, db: Session = Depends(get_db)):
    """删除 LLM 配置"""
    config = db.query(LlmConfig).filter(LlmConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="LLM config not found")
    db.delete(config)
    db.commit()
    return {"data": None}


@router.post("/configs/{config_id}/activate")
def activate_config(config_id: str, db: Session = Depends(get_db)):
    """激活指定 LLM 配置（同时停用其他配置）"""
    config = db.query(LlmConfig).filter(LlmConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="LLM config not found")

    db.query(LlmConfig).filter(LlmConfig.id != config_id).update({"is_active": False})
    config.is_active = True
    db.commit()
    db.refresh(config)
    return {"data": _to_response(config)}


@router.post("/test")
async def test_connection(body: LlmConfigTestRequest):
    """测试 LLM 连通性"""
    from app.services.llm_client import chat_completion

    try:
        response = await chat_completion(
            provider=body.provider,
            base_url=body.base_url,
            api_key=body.api_key,
            model=body.model_name,
            system_prompt="You are a helpful assistant.",
            user_prompt="Say 'Connection successful' in exactly 3 words.",
        )
        return {
            "data": {
                "success": True,
                "message": "Connection successful",
                "response_preview": response.text[:200] if response.text else "(empty)",
            }
        }
    except Exception as e:
        logger.warning("LLM connection test failed: %s", str(e))
        return {
            "data": {
                "success": False,
                "message": f"Connection failed: {str(e)}",
                "response_preview": "",
            }
        }
