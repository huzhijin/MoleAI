"""
功能：LLM 驱动的 qPCR 引物探针设计服务
作用：调用 LLM API 基于病原体序列和设计参数, 智能生成引物-探针组合方案
创建时间：2026-02-26
最后修改：2026-02-26
"""
import json
import logging
import re
from typing import Final

from app.services.llm_client import LlmResponse, chat_completion

logger = logging.getLogger(__name__)

MAX_REPRESENTATIVE_SEQUENCES: Final[int] = 5
SEQUENCE_PREVIEW_LENGTH: Final[int] = 500

DEFAULT_AMPLICON_MIN: Final[int] = 70
DEFAULT_AMPLICON_MAX: Final[int] = 200
DEFAULT_TM_MIN: Final[float] = 58.0
DEFAULT_TM_MAX: Final[float] = 62.0
DEFAULT_PROBE_LABEL: Final[str] = "FAM"
DEFAULT_NUM_SETS: Final[int] = 3

WALLACE_RULE_THRESHOLD: Final[int] = 20
NN_COEFFICIENT: Final[float] = 64.9
NN_GC_WEIGHT: Final[float] = 41.0
NN_OFFSET: Final[float] = 16.4

IUPAC_BASES: Final[set[str]] = {
    "A", "T", "G", "C", "U",
    "R", "Y", "S", "W", "K", "M",
    "B", "D", "H", "V", "N",
}

DEGENERATE_GC_FRACTION: Final[dict[str, float]] = {
    "G": 1.0, "C": 1.0,
    "S": 1.0,
    "A": 0.0, "T": 0.0, "U": 0.0, "W": 0.0,
    "R": 0.5, "Y": 0.5, "K": 0.5, "M": 0.5,
    "B": 2 / 3, "V": 2 / 3,
    "D": 1 / 3, "H": 1 / 3,
    "N": 0.5,
}

DESIGN_COLLECTION_KEYS: Final[tuple[str, ...]] = (
    "designs",
    "primer_sets",
    "primer_probe_sets",
    "primer_designs",
    "results",
    "data",
)


def _build_tool_definition() -> dict[str, object]:
    """构建 Claude tool_use 工具定义, 用于获取结构化引物设计输出"""
    return {
        "name": "submit_primer_designs",
        "description": "Submit designed primer-probe sets for qPCR assay",
        "input_schema": {
            "type": "object",
            "properties": {
                "designs": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "forward_primer_name": {"type": "string"},
                            "forward_primer_seq": {"type": "string"},
                            "reverse_primer_name": {"type": "string"},
                            "reverse_primer_seq": {"type": "string"},
                            "probe_name": {"type": "string"},
                            "probe_seq": {"type": "string"},
                            "probe_label": {"type": "string"},
                            "amplicon_length": {"type": "integer"},
                            "design_rationale": {"type": "string"},
                            "score": {"type": "number"},
                        },
                        "required": [
                            "name",
                            "forward_primer_seq",
                            "reverse_primer_seq",
                            "probe_seq",
                            "design_rationale",
                            "score",
                        ],
                    },
                },
            },
            "required": ["designs"],
        },
    }


def _build_system_prompt() -> str:
    """构建 Claude 系统提示词, 确立 qPCR 引物设计专家角色和规则约束"""
    return (
        "You are an expert molecular biologist specializing in qPCR "
        "(quantitative Polymerase Chain Reaction) primer and TaqMan probe "
        "design. You have deep knowledge of:\n"
        "- Oligonucleotide thermodynamics and hybridization kinetics\n"
        "- Pathogen genomics and conserved region identification\n"
        "- Diagnostic assay development for clinical microbiology\n\n"
        "## Strict Design Rules\n\n"
        "### Primer Requirements\n"
        "- Melting temperature (Tm): 58-62 C, optimal 60 C\n"
        "- Length: 18-25 bp\n"
        "- GC content: 40-60%\n"
        "- No runs of 4 or more identical consecutive bases\n"
        "- Avoid strong self-complementarity and primer dimers\n"
        "- 3' end should have 1-2 G/C bases (GC clamp) for stable priming\n"
        "- Avoid 3' end complementarity between forward and reverse primers\n\n"
        "### Probe Requirements (TaqMan)\n"
        "- Tm: 68-72 C (8-10 C above primer Tm)\n"
        "- Length: 18-30 bp\n"
        "- GC content: 40-60%\n"
        "- 5' end of probe MUST NOT be G (quenches reporter fluorescence)\n"
        "- No runs of 4 or more identical consecutive bases\n"
        "- Probe binds between the two primers on the same strand\n\n"
        "### Amplicon Requirements\n"
        "- Target conserved genomic regions for multi-strain coverage\n"
        "- Amplicon length must fall within the user-specified range\n"
        "- Consider using IUPAC degenerate bases where sequence variability "
        "exists across strains\n\n"
        "### Scoring\n"
        "- Score each design from 0.0 to 1.0 based on overall quality\n"
        "- Factors: Tm optimality, GC balance, lack of secondary structures, "
        "conservation across strains, amplicon efficiency\n\n"
        "You MUST call the submit_primer_designs tool to return your designs "
        "as structured data. All sequences must be written 5' to 3'."
    )


def _select_representative_sequences(
    sequences: list[dict[str, str | int]],
) -> list[dict[str, str | int]]:
    """
    从序列列表中选取代表性子集, 避免发送过多数据到 LLM

    优先选择长度多样性最大的序列, 最多返回 MAX_REPRESENTATIVE_SEQUENCES 条

    @param sequences - 预处理后的序列字典列表
    @returns 代表性序列子集
    """
    if len(sequences) <= MAX_REPRESENTATIVE_SEQUENCES:
        return sequences

    sorted_seqs = sorted(sequences, key=lambda s: s.get("length", 0))
    total = len(sorted_seqs)
    step = total / MAX_REPRESENTATIVE_SEQUENCES
    indices = [int(i * step) for i in range(MAX_REPRESENTATIVE_SEQUENCES)]
    return [sorted_seqs[i] for i in indices]


def _truncate_sequence(seq: str) -> str:
    """截断过长的序列, 保留前后各一半并标注省略信息"""
    if len(seq) <= SEQUENCE_PREVIEW_LENGTH:
        return seq
    half = SEQUENCE_PREVIEW_LENGTH // 2
    omitted = len(seq) - SEQUENCE_PREVIEW_LENGTH
    return f"{seq[:half]}...({omitted} bp omitted)...{seq[-half:]}"


def _build_user_prompt(
    pathogen: str,
    gene: str,
    sequences: list[dict[str, str | int]],
    knowledge_context: str,
    params: dict[str, object],
) -> str:
    """
    构建用户提示词, 包含目标信息/序列/参数/历史知识

    @param pathogen - 病原体名称
    @param gene - 目标基因名称
    @param sequences - 预处理序列列表
    @param knowledge_context - RAG 检索的历史实验知识
    @param params - 设计参数字典
    @returns 完整的用户提示词文本
    """
    representative = _select_representative_sequences(sequences)

    amplicon_min = params.get("amplicon_min", DEFAULT_AMPLICON_MIN)
    amplicon_max = params.get("amplicon_max", DEFAULT_AMPLICON_MAX)
    tm_min = params.get("tm_min", DEFAULT_TM_MIN)
    tm_max = params.get("tm_max", DEFAULT_TM_MAX)
    probe_label = params.get("probe_label", DEFAULT_PROBE_LABEL)
    num_sets = params.get("num_sets", DEFAULT_NUM_SETS)

    lines = [
        "## Target\n",
        f"- Pathogen: {pathogen}",
        f"- Gene: {gene}",
        f"- Total sequences available: {len(sequences)}\n",
        "## Design Parameters\n",
        f"- Amplicon length: {amplicon_min}-{amplicon_max} bp",
        f"- Primer Tm range: {tm_min}-{tm_max} C",
        f"- Probe label: {probe_label}",
        f"- Number of primer-probe sets to design: {num_sets}\n",
        f"## Representative Sequences ({len(representative)} of {len(sequences)})\n",
    ]

    for idx, seq_data in enumerate(representative, start=1):
        accession = seq_data.get("accession", f"seq_{idx}")
        seq_text = str(seq_data.get("sequence", ""))
        length = seq_data.get("length", len(seq_text))
        truncated = _truncate_sequence(seq_text)
        lines.append(f"### Sequence {idx}: {accession} ({length} bp)")
        lines.append(f"```\n{truncated}\n```\n")

    if knowledge_context and knowledge_context.strip():
        lines.append("## Past Experimental Context\n")
        lines.append(knowledge_context.strip())
        lines.append("")

    lines.append(_build_output_instructions(gene, num_sets))
    return "\n".join(lines)


def _build_output_instructions(gene: str, num_sets: int) -> str:
    """构建输出格式说明, 引导 LLM 使用 tool_use 提交结构化结果"""
    return (
        f"## Instructions\n\n"
        f"Design exactly {num_sets} primer-probe sets targeting conserved "
        f"regions of the {gene} gene.\n"
        f"For each set provide:\n"
        f"- A descriptive name\n"
        f"- Forward primer name and sequence (5' to 3')\n"
        f"- Reverse primer name and sequence (5' to 3')\n"
        f"- Probe name, sequence (5' to 3'), and label\n"
        f"- Expected amplicon length\n"
        f"- Design rationale explaining why this region and these oligos "
        f"were chosen\n"
        f"- Quality score (0.0 to 1.0)\n\n"
        f"Call the submit_primer_designs tool with your results."
    )


def _build_json_output_instructions(gene: str, num_sets: int) -> str:
    """构建纯 JSON 输出格式说明, 用于不支持 tool_use 的模型"""
    return (
        f"## Instructions\n\n"
        f"Design exactly {num_sets} primer-probe sets targeting conserved "
        f"regions of the {gene} gene.\n"
        f"For each set provide:\n"
        f"- A descriptive name\n"
        f"- Forward primer name and sequence (5' to 3')\n"
        f"- Reverse primer name and sequence (5' to 3')\n"
        f"- Probe name, sequence (5' to 3'), and label\n"
        f"- Expected amplicon length\n"
        f"- Design rationale explaining why this region and these oligos "
        f"were chosen\n"
        f"- Quality score (0.0 to 1.0)\n\n"
        f"Return your results as a JSON object with a top-level key named "
        f"\"designs\", whose value is an array. Each element must have these "
        f"keys:\n"
        f"name, forward_primer_name, forward_primer_seq, reverse_primer_name, "
        f"reverse_primer_seq, probe_name, probe_seq, probe_label, "
        f"amplicon_length (integer), design_rationale, score (float 0-1).\n\n"
        f"Output ONLY the JSON object, no other text before or after it."
    )


def _calculate_gc(seq: str) -> float:
    """
    计算寡核苷酸序列的 GC 含量百分比, 支持 IUPAC 简并碱基

    @param seq - 核苷酸序列 (5' to 3')
    @returns GC 含量百分比 (0.0 - 100.0)
    """
    if not seq:
        return 0.0

    upper = seq.upper().replace(" ", "")
    gc_sum = sum(DEGENERATE_GC_FRACTION.get(base, 0.0) for base in upper)
    valid_count = sum(1 for base in upper if base in IUPAC_BASES)

    if valid_count == 0:
        return 0.0

    return round(gc_sum / valid_count * 100.0, 2)


def _calculate_tm_basic(seq: str) -> float:
    """
    基础 Tm 计算: 短序列使用 Wallace 规则, 长序列使用修正公式

    Wallace 规则 (<=20 bp): Tm = 2*(A+T) + 4*(G+C)
    修正公式 (>20 bp): Tm = 64.9 + 41*(nG+nC - 16.4) / length

    @param seq - 核苷酸序列
    @returns 预估熔解温度 (摄氏度)
    """
    if not seq:
        return 0.0

    upper = seq.upper().replace(" ", "")
    length = len(upper)
    if length == 0:
        return 0.0

    gc_count = sum(1 for base in upper if base in ("G", "C"))
    at_count = sum(1 for base in upper if base in ("A", "T", "U"))

    if length <= WALLACE_RULE_THRESHOLD:
        return round(2.0 * at_count + 4.0 * gc_count, 1)

    return round(
        NN_COEFFICIENT + NN_GC_WEIGHT * (gc_count - NN_OFFSET) / length,
        1,
    )


def _enrich_oligo(design: dict[str, object], key: str) -> None:
    """为单条寡核苷酸序列计算并填充 Tm/GC/长度属性"""
    seq = str(design.get(f"{key}_seq", "")).strip().upper()
    if not seq:
        return
    design[f"{key}_seq"] = seq
    design[f"{key}_length"] = len(seq)
    design[f"{key}_gc"] = _calculate_gc(seq)
    design[f"{key}_tm"] = _calculate_tm_basic(seq)


def _validate_and_enrich(designs: list[dict[str, object]]) -> list[dict[str, object]]:
    """
    校验并丰富引物设计结果, 为每条寡核苷酸补充计算属性

    @param designs - LLM 返回的原始设计列表
    @returns 包含 Tm/GC/长度等计算属性的完整设计列表
    @raises ValueError 当设计数据缺少必要字段时抛出
    """
    enriched: list[dict[str, object]] = []

    for idx, design in enumerate(designs):
        _validate_required_fields(design, idx)

        _enrich_oligo(design, "forward_primer")
        _enrich_oligo(design, "reverse_primer")
        _enrich_oligo(design, "probe")

        design.setdefault("probe_label", DEFAULT_PROBE_LABEL)
        design["score"] = _clamp_score(design.get("score", 0.5))

        enriched.append(design)

    return enriched


def _validate_required_fields(design: dict[str, object], index: int) -> None:
    """校验单个设计方案的必要字段是否存在"""
    required = ("forward_primer_seq", "reverse_primer_seq", "probe_seq")
    for field in required:
        value = design.get(field)
        if not value or not str(value).strip():
            raise ValueError(
                f"设计方案 #{index + 1} 缺少必要字段: {field}"
            )


def _clamp_score(raw_score: object) -> float:
    """将评分限制在 0.0 - 1.0 范围内"""
    try:
        score = float(str(raw_score))
    except (ValueError, TypeError):
        return 0.5
    return round(max(0.0, min(1.0, score)), 3)


def _extract_balanced_json_block(
    text: str,
    opener: str,
    closer: str,
) -> str | None:
    """从文本中提取首个括号平衡的 JSON 片段"""
    start = text.find(opener)
    if start == -1:
        return None

    depth = 0
    in_string = False
    escaped = False

    for idx in range(start, len(text)):
        char = text[idx]

        if escaped:
            escaped = False
            continue

        if in_string:
            if char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
            continue

        if char == opener:
            depth += 1
        elif char == closer:
            depth -= 1
            if depth == 0:
                return text[start:idx + 1]

    return None


def _extract_designs_from_payload(payload: object) -> list[dict[str, object]] | None:
    """从多种 JSON 结构中抽取设计列表"""
    if isinstance(payload, list):
        if payload and all(isinstance(item, dict) for item in payload):
            return [dict(item) for item in payload]
        return None

    if isinstance(payload, dict):
        required = {"forward_primer_seq", "reverse_primer_seq", "probe_seq"}
        if required.issubset(payload):
            return [payload]

        for key in DESIGN_COLLECTION_KEYS:
            extracted = _extract_designs_from_payload(payload.get(key))
            if extracted:
                return extracted

        for value in payload.values():
            extracted = _extract_designs_from_payload(value)
            if extracted:
                return extracted

    return None


def _parse_designs_from_text(text: str) -> list[dict[str, object]]:
    """从 LLM 文本响应中提取设计 JSON"""
    normalized = text.strip()
    if not normalized:
        raise ValueError("LLM 返回内容为空")

    normalized = re.sub(r"```(?:json)?", "", normalized, flags=re.IGNORECASE)
    normalized = normalized.replace("```", "").strip()

    candidates = [normalized]
    for opener, closer in (("[", "]"), ("{", "}")):
        block = _extract_balanced_json_block(normalized, opener, closer)
        if block and block not in candidates:
            candidates.append(block)

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue

        extracted = _extract_designs_from_payload(parsed)
        if extracted:
            logger.info("从文本响应中成功提取 %d 套引物方案", len(extracted))
            return extracted

    array_start = normalized.find("[")
    if array_start != -1:
        truncated = normalized[array_start:]
        open_braces = truncated.count("{") - truncated.count("}")
        repaired = truncated + "}" * max(open_braces, 0)
        if not repaired.endswith("]"):
            repaired += "]"
        try:
            parsed = json.loads(repaired)
        except json.JSONDecodeError:
            parsed = None
        extracted = _extract_designs_from_payload(parsed)
        if extracted:
            logger.warning("LLM 返回被截断, 已恢复 %d 套完整方案", len(extracted))
            return extracted

    raise ValueError(
        f"LLM 未返回可解析的引物设计 JSON，响应前300字符: {normalized[:300]}"
    )


def _extract_tool_results(response: LlmResponse) -> list[dict[str, object]]:
    """
    从统一 LLM 响应中提取 tool_use 调用的结构化结果

    @param response - LlmResponse 统一响应对象
    @returns 引物设计方案列表
    @raises ValueError 响应中未找到有效的 tool_use 内容时抛出
    """
    for tc in response.tool_calls:
        if tc.get("name") == "submit_primer_designs":
            input_data = tc.get("input", {})
            if isinstance(input_data, dict) and "designs" in input_data:
                return list(input_data["designs"])

    raise ValueError("LLM 响应中未找到 submit_primer_designs 工具调用")


def _parse_text_fallback(response: LlmResponse) -> list[dict[str, object]]:
    """
    当 tool_use 失败时, 尝试从文本响应中解析 JSON 作为兜底策略

    @param response - LlmResponse 统一响应对象
    @returns 引物设计方案列表
    @raises ValueError 无法从文本中解析设计方案时抛出
    """
    return _parse_designs_from_text(response.text)


async def design_primers(
    pathogen: str,
    gene: str,
    sequences: list[dict[str, str | int]],
    knowledge_context: str,
    params: dict[str, object],
    llm_config: dict[str, str] | None = None,
) -> list[dict[str, object]]:
    """
    调用 LLM API 设计 qPCR 引物-探针组合

    完整流程: 构建提示词 -> 调用 LLM -> 解析结构化结果 -> 校验并丰富

    @param pathogen - 目标病原体名称
    @param gene - 目标基因名称
    @param sequences - 预处理后的序列列表 (keys: accession, sequence, length)
    @param knowledge_context - RAG 检索的历史实验知识上下文
    @param params - 设计参数 (amplicon_min/max, tm_min/max, probe_label, num_sets)
    @param llm_config - LLM 配置 (provider, base_url, api_key, model_name)
    @returns 包含完整属性的引物-探针设计方案列表
    @raises ValueError 参数校验失败或响应解析失败时抛出
    """
    _validate_design_inputs(pathogen, gene, sequences)

    if not llm_config:
        llm_config = _load_active_llm_config()

    system_prompt = _build_system_prompt()
    user_prompt = _build_user_prompt(
        pathogen, gene, sequences, knowledge_context, params,
    )
    tool_definition = _build_tool_definition()

    raw_designs = await _call_llm_api(
        system_prompt, user_prompt, tool_definition, llm_config,
    )

    enriched = _validate_and_enrich(raw_designs)
    logger.info(
        "引物设计完成, pathogen=%s, gene=%s, 共 %d 套方案",
        pathogen, gene, len(enriched),
    )
    return enriched


def _load_active_llm_config() -> dict[str, str]:
    """从数据库读取当前激活的 LLM 配置"""
    from app.database import SessionLocal
    from app.models.llm_config import LlmConfig

    db = SessionLocal()
    try:
        config = db.query(LlmConfig).filter(LlmConfig.is_active == True).first()
        if not config:
            raise ValueError(
                "No active LLM configuration found. "
                "Please configure an LLM provider in Settings."
            )
        return {
            "provider": config.provider,
            "base_url": config.base_url,
            "api_key": config.api_key,
            "model_name": config.model_name,
        }
    finally:
        db.close()


def _validate_design_inputs(
    pathogen: str,
    gene: str,
    sequences: list[dict[str, str | int]],
) -> None:
    """校验 design_primers 入参合法性"""
    if not pathogen or not pathogen.strip():
        raise ValueError("pathogen 参数不能为空")
    if not gene or not gene.strip():
        raise ValueError("gene 参数不能为空")
    if not sequences:
        raise ValueError("sequences 列表不能为空, 至少需要 1 条序列")


async def _call_llm_api(
    system_prompt: str,
    user_prompt: str,
    tool_definition: dict[str, object],
    llm_config: dict[str, str],
) -> list[dict[str, object]]:
    """
    执行 LLM API 调用并提取设计结果

    策略: 先尝试 tool_use 模式; 若模型/渠道不支持 tool calling,
    自动降级为纯文本 JSON 模式重新请求

    @param system_prompt - 系统角色提示词
    @param user_prompt - 用户请求提示词
    @param tool_definition - tool_use 工具定义
    @param llm_config - LLM 配置字典
    @returns 原始引物设计方案列表
    """
    try:
        response = await chat_completion(
            provider=llm_config["provider"],
            base_url=llm_config["base_url"],
            api_key=llm_config["api_key"],
            model=llm_config["model_name"],
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            tools=[tool_definition],
            tool_choice={"type": "tool", "name": "submit_primer_designs"},
        )

        try:
            return _extract_tool_results(response)
        except ValueError:
            logger.warning("tool_use 提取失败, 尝试文本兜底解析")
            return _parse_text_fallback(response)
    except Exception as tool_err:
        logger.warning(
            "tool_use 模式调用失败 (%s), 降级为纯文本 JSON 模式",
            str(tool_err),
        )

    return await _call_llm_api_text_mode(
        system_prompt, user_prompt, llm_config,
    )


async def _call_llm_api_text_mode(
    system_prompt: str,
    user_prompt: str,
    llm_config: dict[str, str],
) -> list[dict[str, object]]:
    """
    纯文本 JSON 模式调用 LLM, 不使用 tool_use

    用于不支持函数调用的模型/渠道

    @param system_prompt - 系统角色提示词
    @param user_prompt - 用户请求提示词
    @param llm_config - LLM 配置字典
    @returns 原始引物设计方案列表
    """
    json_system = system_prompt + (
        "\n\nIMPORTANT: You MUST respond with a valid JSON object only. "
        "The JSON object must have a top-level key named \"designs\" whose "
        "value is an array. Do NOT use markdown code fences and do NOT add "
        "any explanation text."
    )

    json_user_prompt = user_prompt.replace(
        "Call the submit_primer_designs tool with your results.",
        "Return your results as a JSON object with this shape:\n"
        "{\"designs\": [...]}.\n"
        "Each array element must have these keys:\n"
        "name, forward_primer_name, forward_primer_seq, reverse_primer_name, "
        "reverse_primer_seq, probe_name, probe_seq, probe_label, "
        "amplicon_length (integer), design_rationale, score (float 0-1).\n\n"
        "Output ONLY the JSON object, no markdown fences, no other text.",
    )

    try:
        response = await chat_completion(
            provider=llm_config["provider"],
            base_url=llm_config["base_url"],
            api_key=llm_config["api_key"],
            model=llm_config["model_name"],
            system_prompt=json_system,
            user_prompt=json_user_prompt,
            response_format={"type": "json_object"},
        )
        parsed = _parse_designs_from_text(response.text)
        logger.info("json_object 模式成功解析 %d 个设计方案", len(parsed))
        return parsed
    except Exception as json_object_err:
        logger.warning(
            "json_object 模式失败 (%s), 回退到宽松文本 JSON 模式",
            str(json_object_err),
        )

    response = await chat_completion(
        provider=llm_config["provider"],
        base_url=llm_config["base_url"],
        api_key=llm_config["api_key"],
        model=llm_config["model_name"],
        system_prompt=json_system,
        user_prompt=json_user_prompt,
    )

    text = response.text.strip()
    logger.info(
        "宽松文本模式 LLM 响应长度=%d, 前500字符: %s",
        len(text),
        text[:500] if text else "(empty)",
    )
    parsed = _parse_designs_from_text(text)
    logger.info("宽松文本 JSON 模式成功解析 %d 个设计方案", len(parsed))
    return parsed
