"""
功能：实验结果分析服务
作用：解析 qPCR 实验数据, 计算扩增效率/线性度/综合评分, 筛选最优引物探针组合
创建时间：2026-02-26
最后修改：2026-02-26
"""

import logging
import math
from collections import defaultdict
from typing import Optional

logger = logging.getLogger(__name__)

R_SQUARED_LINEAR_THRESHOLD = 0.98
IDEAL_EFFICIENCY = 100.0
MAX_BEST_COMBINATIONS = 5
MIN_BEST_COMBINATIONS = 3


def _validate_regression_inputs(x_values: list[float], y_values: list[float]) -> None:
    """验证线性回归输入参数"""
    if len(x_values) != len(y_values):
        raise ValueError(f"x 和 y 长度不一致: {len(x_values)} vs {len(y_values)}")
    if len(x_values) < 2:
        raise ValueError("线性回归至少需要 2 个数据点")


def _linear_regression(
    x_values: list[float],
    y_values: list[float],
) -> tuple[float, float, float]:
    """
    简单线性回归 (无 numpy 依赖)

    使用最小二乘法计算 y = slope * x + intercept

    @param x_values - 自变量列表
    @param y_values - 因变量列表
    @returns (slope, intercept, r_squared)
    @raises ValueError x/y 长度不一致或数据不足时抛出
    """
    _validate_regression_inputs(x_values, y_values)

    n = len(x_values)
    sum_x = sum(x_values)
    sum_y = sum(y_values)
    sum_xy = sum(xi * yi for xi, yi in zip(x_values, y_values))
    sum_x2 = sum(xi * xi for xi in x_values)

    denominator = n * sum_x2 - sum_x * sum_x
    if abs(denominator) < 1e-12:
        raise ValueError("x 值方差为零, 无法进行线性回归")

    slope = (n * sum_xy - sum_x * sum_y) / denominator
    intercept = (sum_y - slope * sum_x) / n
    r_squared = _calculate_r_squared(x_values, y_values, slope, intercept)

    return slope, intercept, r_squared


def _calculate_r_squared(
    x_values: list[float],
    y_values: list[float],
    slope: float,
    intercept: float,
) -> float:
    """
    根据回归结果计算决定系数 R^2

    R^2 = 1 - SS_res / SS_tot

    @returns R^2 值, 范围 [0, 1]
    """
    n = len(y_values)
    mean_y = sum(y_values) / n

    ss_tot = sum((yi - mean_y) ** 2 for yi in y_values)
    ss_res = sum((yi - (slope * xi + intercept)) ** 2 for xi, yi in zip(x_values, y_values))

    if abs(ss_tot) < 1e-12:
        return 0.0

    r_squared = 1.0 - ss_res / ss_tot
    return max(0.0, min(r_squared, 1.0))


def _parse_concentration_to_log10(concentration: str) -> Optional[float]:
    """
    将浓度字符串转换为 log10 值

    支持格式: "10^5", "1e5", "100000", "1.0e5"

    @param concentration - 浓度字符串
    @returns log10 值, 解析失败返回 None
    """
    cleaned = concentration.strip().replace(" ", "")

    if "^" in cleaned:
        return _parse_caret_notation(cleaned)

    try:
        numeric = float(cleaned)
        if numeric > 0:
            return math.log10(numeric)
    except (ValueError, OverflowError):
        pass

    logger.warning("无法解析浓度值: %s", concentration)
    return None


def _parse_caret_notation(cleaned: str) -> Optional[float]:
    """
    解析 "base^exponent" 格式的浓度表示

    @param cleaned - 去除空格后的字符串
    @returns log10 值, 解析失败返回 None
    """
    parts = cleaned.split("^")
    if len(parts) != 2:
        return None
    try:
        base = float(parts[0])
        exponent = float(parts[1])
        if base > 0:
            return math.log10(base) * exponent
    except (ValueError, OverflowError):
        pass
    return None


def _safe_float(value: str | float | None) -> Optional[float]:
    """安全地将值转换为浮点数, 失败或无效值返回 None"""
    if value is None:
        return None
    try:
        result = float(value)
        if math.isnan(result) or math.isinf(result):
            return None
        return result
    except (ValueError, TypeError):
        return None


def _compute_efficiency(
    valid_points: list[tuple[float, float]],
) -> tuple[float, float]:
    """
    根据有效数据点计算扩增效率和 R^2

    efficiency = (10^(-1/slope) - 1) * 100

    @param valid_points - (log10浓度, Ct值) 数据点列表
    @returns (efficiency_percentage, r_squared)
    """
    x_vals = [p[0] for p in valid_points]
    y_vals = [p[1] for p in valid_points]

    try:
        slope, _intercept, r_squared = _linear_regression(x_vals, y_vals)
    except ValueError as exc:
        logger.warning("线性回归失败: %s", exc)
        return 0.0, 0.0

    if abs(slope) < 1e-12:
        return 0.0, r_squared

    efficiency = (math.pow(10, -1.0 / slope) - 1.0) * 100.0
    return efficiency, r_squared


def _calculate_score(
    efficiency: float,
    r_squared: float,
    mean_ct: float,
) -> float:
    """
    计算组合综合评分 (分值越高越好)

    评分依据:
    - 扩增效率接近 100%: 偏差越小分越高 (权重 40%)
    - R^2 越高越好 (权重 40%)
    - 平均 Ct 值越低越好 (权重 20%)

    @returns 综合评分 (0-100 范围)
    """
    efficiency_deviation = abs(efficiency - IDEAL_EFFICIENCY)
    efficiency_score = max(0.0, 100.0 - efficiency_deviation * 2.0)
    r_squared_score = r_squared * 100.0
    ct_score = max(0.0, 100.0 - mean_ct * 2.0) if mean_ct > 0 else 0.0

    return efficiency_score * 0.4 + r_squared_score * 0.4 + ct_score * 0.2


def _collect_ct_and_regression_data(
    results: list[dict[str, str | float | None]],
) -> tuple[dict[str, float | None], list[tuple[float, float]]]:
    """
    从结果列表中提取 Ct 值映射和回归数据点

    @returns (浓度到Ct的映射, 有效回归数据点列表)
    """
    ct_values: dict[str, float | None] = {}
    valid_points: list[tuple[float, float]] = []

    for result in results:
        conc = str(result.get("concentration", ""))
        ct_val = _safe_float(result.get("ct_value"))
        ct_values[conc] = ct_val

        if ct_val is not None:
            log_conc = _parse_concentration_to_log10(conc)
            if log_conc is not None:
                valid_points.append((log_conc, ct_val))

    return ct_values, valid_points


def _analyze_single_combination(
    combination_name: str,
    results: list[dict[str, str | float | None]],
) -> dict[str, str | float | bool | dict[str, float | None]]:
    """
    分析单个组合的 Ct 值数据

    @param combination_name - 组合名称
    @param results - 该组合的结果列表
    @returns 分析结果字典
    """
    ct_values, valid_points = _collect_ct_and_regression_data(results)
    all_ct = [v for v in ct_values.values() if v is not None]
    mean_ct = sum(all_ct) / len(all_ct) if all_ct else 0.0
    efficiency, r_squared, is_linear = _compute_regression_metrics(valid_points)
    score = _calculate_score(efficiency, r_squared, mean_ct)

    return {
        "combination_name": combination_name,
        "ct_values": ct_values,
        "amplification_efficiency": round(efficiency, 2),
        "r_squared": round(r_squared, 4),
        "is_linear": is_linear,
        "mean_ct": round(mean_ct, 2),
        "score": round(score, 2),
    }


def _compute_regression_metrics(
    valid_points: list[tuple[float, float]],
) -> tuple[float, float, bool]:
    """
    计算回归相关指标: 效率、R^2、线性判定

    @returns (efficiency, r_squared, is_linear)
    """
    if len(valid_points) < 2:
        return 0.0, 0.0, False

    efficiency, r_squared = _compute_efficiency(valid_points)
    is_linear = r_squared > R_SQUARED_LINEAR_THRESHOLD
    return efficiency, r_squared, is_linear


def _select_best_combinations(
    sorted_combinations: list[dict[str, str | float | bool | dict[str, float | None]]],
) -> list[str]:
    """
    从排序后的组合列表中选取最优组合 (3-5 个)

    @returns 最优组合名称列表
    """
    count = min(
        MAX_BEST_COMBINATIONS,
        max(MIN_BEST_COMBINATIONS, len(sorted_combinations)),
    )
    count = min(count, len(sorted_combinations))
    best: list[str] = []
    for combo in sorted_combinations[:count]:
        name: str = combo["combination_name"]  # type: ignore[assignment]
        best.append(name)
    return best


def _build_analysis_summary(
    sorted_combinations: list[dict[str, str | float | bool | dict[str, float | None]]],
    best_names: list[str],
) -> str:
    """
    生成分析结果的文字摘要

    @returns 多行文字摘要
    """
    lines: list[str] = [
        f"共分析 {len(sorted_combinations)} 个引物探针组合",
        f"推荐最优组合: {', '.join(best_names)}",
    ]
    for combo in sorted_combinations[:MAX_BEST_COMBINATIONS]:
        lines.append(
            f"  - {combo['combination_name']}: "
            f"效率={combo['amplification_efficiency']}%, "
            f"R2={combo['r_squared']}, "
            f"评分={combo['score']}"
        )
    return "\n".join(lines)


def _group_results_by_combination(
    results: list[dict[str, str | float | None]],
) -> dict[str, list[dict[str, str | float | None]]]:
    """
    按 combination_name 分组结果

    @raises ValueError 无有效数据时抛出
    """
    if not results:
        raise ValueError("results 列表不能为空")

    grouped: dict[str, list[dict[str, str | float | None]]] = defaultdict(list)
    for result in results:
        combo_name = str(result.get("combination_name", ""))
        if combo_name:
            grouped[combo_name].append(result)

    if not grouped:
        raise ValueError("未找到有效的 combination_name 数据")

    return dict(grouped)


def analyze_ct_results(
    results: list[dict[str, str | float | None]],
) -> dict[str, list[dict[str, str | float | bool | dict[str, float | None]]] | list[str] | str]:
    """
    分析 qPCR Ct 值实验结果

    对每个组合计算扩增效率、线性度、综合评分, 并推荐最优组合

    @param results - 结果列表, 每项含 combination_name/concentration/ct_value
    @returns 分析报告字典, 含 combinations/best_combinations/summary
    @raises ValueError 输入为空或无有效数据时抛出
    """
    grouped = _group_results_by_combination(results)

    analyses: list[dict[str, str | float | bool | dict[str, float | None]]] = []
    for combo_name, combo_results in grouped.items():
        analyses.append(_analyze_single_combination(combo_name, combo_results))

    analyses.sort(key=lambda a: float(a.get("score", 0.0)), reverse=True)  # type: ignore[arg-type]
    best_names = _select_best_combinations(analyses)
    summary = _build_analysis_summary(analyses, best_names)

    logger.info("Ct 分析完成: %d 个组合, 最优: %s", len(analyses), best_names)
    return {"combinations": analyses, "best_combinations": best_names, "summary": summary}


def parse_experiment_excel(
    file_content: bytes,
    filename: str = "",
) -> list[dict[str, str | float | None]]:
    """
    解析上传的 qPCR 实验数据文件

    支持 ABI 7500/QuantStudio、宏石 SLAN、鲲鹏 Archimed、雅睿 MA-6000 等仪器
    支持 .xlsx, .xls, .csv 格式

    @param file_content - 文件二进制内容
    @param filename - 文件名 (用于格式检测)
    @returns 结果字典列表, 每项含 combination_name/concentration/ct_value
    @raises ValueError 文件无法解析或未找到 Ct 数据时抛出
    """
    from app.services.excel_parsers import parse_qpcr_file

    if not file_content:
        raise ValueError("file_content 不能为空")

    return parse_qpcr_file(file_content, filename)
