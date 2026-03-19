"""
功能：统一 LLM 调用客户端
作用：支持 OpenAI 兼容格式和 Anthropic 原生格式的多供应商切换
创建时间：2026-02-26
最后修改：2026-02-26
"""
import json
import logging
from typing import Final

import ssl

import httpx

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT: Final[float] = 120.0

def _make_ssl_context() -> ssl.SSLContext:
    """创建跳过证书验证的 SSL 上下文 (适配企业代理/防火墙环境)"""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx
MAX_TOKENS: Final[int] = 8192

PROVIDER_ANTHROPIC: Final[str] = "anthropic"
PROVIDER_OPENAI_COMPATIBLE: Final[str] = "openai_compatible"


class LlmResponse:
    """统一的 LLM 响应封装"""

    def __init__(self, text: str, tool_calls: list[dict[str, object]] | None = None):
        self.text = text
        self.tool_calls = tool_calls or []


async def chat_completion(
    provider: str,
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    tools: list[dict[str, object]] | None = None,
    tool_choice: dict[str, str] | None = None,
    response_format: dict[str, object] | None = None,
) -> LlmResponse:
    """
    统一调用接口，根据 provider 分发到不同协议

    @param provider - 供应商类型: "anthropic" 或 "openai_compatible"
    @param base_url - API 基础 URL
    @param api_key - API 密钥
    @param model - 模型名称
    @param system_prompt - 系统提示词
    @param user_prompt - 用户提示词
    @param tools - 工具定义列表 (Anthropic 格式)
    @param tool_choice - 工具选择策略
    @returns LlmResponse 统一响应对象
    """
    if provider == PROVIDER_ANTHROPIC:
        return await _call_anthropic(
            base_url,
            api_key,
            model,
            system_prompt,
            user_prompt,
            tools,
            tool_choice,
        )
    return await _call_openai_compatible(
        base_url,
        api_key,
        model,
        system_prompt,
        user_prompt,
        tools,
        tool_choice,
        response_format,
    )


async def _call_anthropic(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    tools: list[dict[str, object]] | None,
    tool_choice: dict[str, str] | None,
) -> LlmResponse:
    """调用 Anthropic 原生 API"""
    import anthropic

    url = base_url.rstrip("/") if base_url else None
    client_kwargs: dict[str, object] = {"api_key": api_key}
    if url:
        client_kwargs["base_url"] = url

    http_client = httpx.AsyncClient(verify=_make_ssl_context())
    client_kwargs["http_client"] = http_client

    client = anthropic.AsyncAnthropic(**client_kwargs)

    kwargs: dict[str, object] = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    if tools:
        kwargs["tools"] = tools
    if tool_choice:
        kwargs["tool_choice"] = tool_choice

    logger.info("Anthropic API call, model=%s", model)
    response = await client.messages.create(**kwargs)
    logger.info(
        "Anthropic response, stop_reason=%s, usage=%s",
        response.stop_reason,
        response.usage,
    )

    text_parts: list[str] = []
    tool_calls: list[dict[str, object]] = []

    for block in response.content:
        if block.type == "text":
            text_parts.append(block.text)
        elif block.type == "tool_use":
            tool_calls.append({
                "name": block.name,
                "input": block.input,
            })

    return LlmResponse(text="\n".join(text_parts), tool_calls=tool_calls)


def _convert_tools_to_openai_format(
    anthropic_tools: list[dict[str, object]],
) -> list[dict[str, object]]:
    """将 Anthropic 格式的 tools 转换为 OpenAI 格式"""
    openai_tools: list[dict[str, object]] = []
    for tool in anthropic_tools:
        openai_tools.append({
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": tool.get("input_schema", {}),
            },
        })
    return openai_tools


def _convert_tool_choice_to_openai_format(
    anthropic_choice: dict[str, str] | None,
) -> object:
    """将 Anthropic 格式的 tool_choice 转换为 OpenAI 格式"""
    if not anthropic_choice:
        return "auto"

    choice_type = anthropic_choice.get("type", "auto")
    if choice_type == "tool":
        name = anthropic_choice.get("name", "")
        return {"type": "function", "function": {"name": name}}
    if choice_type == "any":
        return "required"
    return "auto"


async def _call_openai_compatible(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    tools: list[dict[str, object]] | None,
    tool_choice: dict[str, str] | None,
    response_format: dict[str, object] | None,
) -> LlmResponse:
    """调用 OpenAI 兼容格式 API (支持 DeepSeek/通义千问/智谱GLM/Kimi 等)"""
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url = f"{url}/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    payload: dict[str, object] = {
        "model": model,
        "messages": messages,
        "max_tokens": MAX_TOKENS,
        "temperature": 0.3,
    }

    if tools:
        openai_tools = _convert_tools_to_openai_format(tools)
        payload["tools"] = openai_tools
        payload["tool_choice"] = _convert_tool_choice_to_openai_format(tool_choice)
    if response_format:
        payload["response_format"] = response_format

    logger.info("OpenAI-compatible API call, url=%s, model=%s", url, model)

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT, verify=_make_ssl_context()) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()

    data = response.json()
    choice = data.get("choices", [{}])[0]
    message = choice.get("message", {})

    text = message.get("content", "") or ""
    tool_calls: list[dict[str, object]] = []

    raw_tool_calls = message.get("tool_calls") or []
    for tc in raw_tool_calls:
        func = tc.get("function", {})
        name = func.get("name", "")
        arguments_str = func.get("arguments", "{}")
        try:
            arguments = json.loads(arguments_str)
        except json.JSONDecodeError:
            arguments = {}
        tool_calls.append({"name": name, "input": arguments})

    logger.info(
        "OpenAI-compatible response, model=%s, tool_calls=%d",
        data.get("model", model),
        len(tool_calls),
    )

    return LlmResponse(text=text, tool_calls=tool_calls)
