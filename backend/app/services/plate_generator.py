"""
功能：96孔板布板方案生成服务
作用：根据引物探针组合和浓度梯度自动生成96孔板排列方案及试剂用量表
创建时间：2026-02-26
最后修改：2026-02-26
"""

import logging
import math

logger = logging.getLogger(__name__)

ROWS: list[str] = list("ABCDEFGH")
COLS: list[int] = list(range(1, 13))
WELLS_PER_PLATE = len(ROWS) * len(COLS)
REAGENT_EXTRA_RATIO = 1.10

PCR_BUFFER_VOLUME = 2.0
MGCL2_VOLUME = 0.09
KCL_VOLUME = 0.6
DNTPS_VOLUME = 0.24
UNG_VOLUME = 0.08
SUPER_TAQ_VOLUME = 0.32
PP_MIX_VOLUME = 0.5


def _build_well_name(row_idx: int, col_idx: int) -> str:
    """根据行列索引构建孔位名称 (例如 A1, B3, H12)"""
    return f"{ROWS[row_idx]}{COLS[col_idx]}"


def _iterate_wells_column_first() -> list[str]:
    """
    按列优先顺序生成全部96个孔位名称

    顺序: A1, B1, ..., H1, A2, B2, ..., H2, ..., A12, ..., H12
    """
    wells: list[str] = []
    for col_idx in range(len(COLS)):
        for row_idx in range(len(ROWS)):
            wells.append(_build_well_name(row_idx, col_idx))
    return wells


def _validate_plate_params(
    combinations: list[dict[str, str]],
    concentrations: list[str],
    replicates: int,
) -> None:
    """
    验证布板参数有效性

    @raises ValueError 参数无效时抛出
    """
    if not combinations:
        raise ValueError("combinations 列表不能为空")
    if not concentrations:
        raise ValueError("concentrations 列表不能为空")
    if replicates < 1:
        raise ValueError("replicates 必须大于 0")

    for idx, combo in enumerate(combinations):
        if "name" not in combo:
            raise ValueError(f"combinations[{idx}] 缺少 'name' 字段")


def _build_well_assignments(
    combinations: list[dict[str, str]],
    concentrations: list[str],
    replicates: int,
) -> list[dict[str, str]]:
    """
    生成所有孔位的分配列表 (按填充顺序)

    每项包含 combination_name, concentration, sample_name

    @returns 按顺序排列的孔位分配列表
    """
    assignments: list[dict[str, str]] = []
    for combo in combinations:
        for replicate_idx in range(replicates):
            for conc in concentrations:
                sample_label = f"{combo['name']}_{conc}"
                if replicates > 1:
                    sample_label = f"{sample_label}_R{replicate_idx + 1}"
                assignments.append(
                    {
                        "combination_name": combo["name"],
                        "concentration": conc,
                        "sample_name": sample_label,
                    }
                )
    return assignments


def _distribute_to_plates(
    assignments: list[dict[str, str]],
    ordered_wells: list[str],
) -> list[dict[str, int | dict[str, dict[str, str]]]]:
    """
    将孔位分配列表按序分配到多块板中

    @param assignments - 按顺序的孔位分配列表
    @param ordered_wells - 列优先排列的96个孔位名称
    @returns 板列表, 每板包含 plate_number 和 wells 字典
    """
    total_plates = math.ceil(len(assignments) / WELLS_PER_PLATE) if assignments else 1
    plates: list[dict[str, int | dict[str, dict[str, str]]]] = []

    for plate_idx in range(total_plates):
        start = plate_idx * WELLS_PER_PLATE
        end = min(start + WELLS_PER_PLATE, len(assignments))
        plate_assignments = assignments[start:end]

        wells: dict[str, dict[str, str]] = {}
        for well_idx, assignment in enumerate(plate_assignments):
            well_name = ordered_wells[well_idx]
            wells[well_name] = assignment

        plates.append(
            {
                "plate_number": plate_idx + 1,
                "wells": wells,
            }
        )

    return plates


def _build_plate_summary(
    plates: list[dict[str, int | dict[str, dict[str, str]]]],
) -> list[str]:
    """
    生成每块板的文字摘要

    @returns 摘要字符串列表
    """
    summary: list[str] = []
    for plate in plates:
        wells: dict[str, dict[str, str]] = plate["wells"]  # type: ignore[assignment]
        combo_names: list[str] = []
        seen: set[str] = set()
        for well_info in wells.values():
            name = well_info["combination_name"]
            if name not in seen:
                seen.add(name)
                combo_names.append(name)
        summary.append(
            f"Plate {plate['plate_number']}: "
            f"{len(combo_names)} 个组合 ({', '.join(combo_names)}), "
            f"{len(wells)} 个孔位"
        )
    return summary


def generate_plate_layout(
    combinations: list[dict[str, str]],
    concentrations: list[str],
    replicates: int = 1,
) -> dict[str, list[dict[str, str | int | dict[str, dict[str, str]]]] | int | list[str]]:
    """
    生成96孔板布板方案, 按列优先填充

    @param combinations - 组合列表, 每项包含 name/forward_primer/reverse_primer/probe
    @param concentrations - 浓度梯度列表 (例如 ["10^5", "10^6", "10^7", "10^8"])
    @param replicates - 每个浓度的重复次数
    @returns 布板方案字典, 包含 plates/total_plates/total_wells_used/summary
    @raises ValueError 参数无效时抛出
    """
    _validate_plate_params(combinations, concentrations, replicates)

    ordered_wells = _iterate_wells_column_first()
    assignments = _build_well_assignments(combinations, concentrations, replicates)
    plates = _distribute_to_plates(assignments, ordered_wells)
    summary = _build_plate_summary(plates)
    total_wells_used = len(assignments)

    logger.info(
        "布板方案生成完成: %d 个组合, %d 块板, %d 个孔位",
        len(combinations),
        len(plates),
        total_wells_used,
    )

    return {
        "plates": plates,
        "total_plates": len(plates),
        "total_wells_used": total_wells_used,
        "summary": summary,
    }


def _calculate_fixed_reagent_volumes() -> list[dict[str, str | float]]:
    """
    获取固定试剂的单反应用量列表

    @returns 试剂列表, 每项包含 name 和 per_reaction
    """
    return [
        {"name": "10x PCR Buffer", "per_reaction": PCR_BUFFER_VOLUME},
        {"name": "MgCl2 (1M)", "per_reaction": MGCL2_VOLUME},
        {"name": "KCl (1M)", "per_reaction": KCL_VOLUME},
        {"name": "dNTPs with dUTP (25mM)", "per_reaction": DNTPS_VOLUME},
        {"name": "UNG enzyme", "per_reaction": UNG_VOLUME},
        {"name": "Super Taq (5U)", "per_reaction": SUPER_TAQ_VOLUME},
    ]


def _calculate_depc_water_volume(volume_per_reaction: float) -> float:
    """
    计算 DEPC 水用量 (总体积减去其他试剂体积)

    @param volume_per_reaction - 单反应总体积 (uL)
    @returns DEPC 水单反应用量 (uL)
    @raises ValueError 总体积不足时抛出
    """
    fixed_total = (
        PCR_BUFFER_VOLUME
        + MGCL2_VOLUME
        + KCL_VOLUME
        + DNTPS_VOLUME
        + UNG_VOLUME
        + SUPER_TAQ_VOLUME
        + PP_MIX_VOLUME
    )
    depc_volume = volume_per_reaction - fixed_total
    if depc_volume < 0:
        raise ValueError(
            f"单反应总体积 {volume_per_reaction} uL 不足以容纳全部试剂 ({fixed_total} uL)"
        )
    return round(depc_volume, 4)


def _validate_reagent_params(
    volume_per_reaction: float,
    num_reactions: int,
) -> None:
    """验证试剂表参数有效性"""
    if volume_per_reaction <= 0:
        raise ValueError("volume_per_reaction 必须大于 0")
    if num_reactions < 1:
        raise ValueError("num_reactions 必须大于 0")


def generate_reagent_table(
    combinations: list[dict[str, str]],
    volume_per_reaction: float = 15.0,
    num_reactions: int = 1,
) -> dict[str, list[dict[str, str | float]] | float]:
    """
    生成 qPCR 试剂用量表

    基于标准 qPCR 反应体系计算各试剂用量, 额外加 10% 余量

    @param combinations - 组合列表 (用于记录上下文)
    @param volume_per_reaction - 单反应总体积 (uL), 默认 15.0
    @param num_reactions - 反应总数
    @returns 试剂用量表字典, 包含 reagents/pp_volume/total_volume
    @raises ValueError 参数无效时抛出
    """
    _validate_reagent_params(volume_per_reaction, num_reactions)

    depc_volume = _calculate_depc_water_volume(volume_per_reaction)
    effective_reactions = math.ceil(num_reactions * REAGENT_EXTRA_RATIO)
    reagents = _build_reagent_list_with_totals(depc_volume, effective_reactions)
    total_volume = round(volume_per_reaction * effective_reactions, 4)

    logger.info(
        "试剂用量表生成完成: %d 种试剂, %d 个反应 (含10%%余量: %d)",
        len(reagents),
        num_reactions,
        effective_reactions,
    )

    return {"reagents": reagents, "pp_volume": PP_MIX_VOLUME, "total_volume": total_volume}


def _build_reagent_list_with_totals(
    depc_volume: float,
    effective_reactions: int,
) -> list[dict[str, str | float]]:
    """
    构建含总量的试剂列表

    @param depc_volume - DEPC 水单反应用量
    @param effective_reactions - 含余量的有效反应数
    @returns 试剂列表, 每项含 name/per_reaction/total
    """
    reagents = _calculate_fixed_reagent_volumes()
    reagents.append({"name": "DEPC water", "per_reaction": depc_volume})
    reagents.append({"name": "PP (primer-probe mix)", "per_reaction": PP_MIX_VOLUME})

    for reagent in reagents:
        per_rxn: float = reagent["per_reaction"]  # type: ignore[assignment]
        reagent["total"] = round(per_rxn * effective_reactions, 4)

    return reagents


def _format_cell_content(well_info: dict[str, str]) -> str:
    """
    格式化单个孔位的显示内容

    @param well_info - 孔位信息字典
    @returns 格式化字符串 (组合名 + 浓度)
    """
    return f"{well_info['combination_name']} {well_info['concentration']}"


def format_plate_as_grid(
    plate: dict[str, int | dict[str, dict[str, str]]],
) -> list[list[str]]:
    """
    将板的孔位字典转换为 8x12 网格用于显示

    第一行为列标题 (空格 + 1-12), 后续每行为行标签 (A-H) + 各列内容

    @param plate - 单块板字典, 包含 wells 映射
    @returns 9行13列的二维字符串列表 (含标题行和标签列)
    """
    wells: dict[str, dict[str, str]] = plate.get("wells", {})  # type: ignore[assignment]

    header_row = [""] + [str(col) for col in COLS]
    grid: list[list[str]] = [header_row]

    for row_label in ROWS:
        row_data: list[str] = [row_label]
        for col_num in COLS:
            well_name = f"{row_label}{col_num}"
            well_info = wells.get(well_name)
            if well_info is not None:
                row_data.append(_format_cell_content(well_info))
            else:
                row_data.append("")
        grid.append(row_data)

    return grid
