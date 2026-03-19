"""
功能：多仪器 qPCR 实验数据解析器
作用：自动识别并解析 ABI 7500/QuantStudio、宏石 SLAN、鲲鹏 Archimed、雅睿 MA-6000 等仪器导出的 Excel/CSV 文件
创建时间：2026-02-27
最后修改：2026-02-27
"""

import csv
import io
import logging
import math
from typing import Optional

logger = logging.getLogger(__name__)

NO_CT_MARKERS = frozenset({
    "undetermined", "noct", "nocq", "-", "n/a", "na", "",
})

INSTRUMENT_ABI_7500 = "abi_7500"
INSTRUMENT_ABI_QS = "abi_quantstudio"
INSTRUMENT_HONGSHI = "hongshi_slan"
INSTRUMENT_KUNPENG = "kunpeng_archimed"
INSTRUMENT_YARUI = "yarui_ma6000"
INSTRUMENT_UNKNOWN = "unknown"


ParsedRow = dict[str, str | float | None]


def _score_parsed_results(results: list[ParsedRow]) -> tuple[int, int, int]:
    """为解析结果打分, 优先选择信息更完整的结果集"""
    non_empty_concentration = 0
    informative_names = 0
    for row in results:
        concentration = str(row.get("concentration", "")).strip()
        combo = str(row.get("combination_name", "")).strip()
        sample = str(row.get("sample_name", "")).strip()
        well = str(row.get("well_position", "")).strip()

        if concentration:
            non_empty_concentration += 1
        if combo and combo != well:
            informative_names += 1
        if sample and sample != well:
            informative_names += 1

    return (non_empty_concentration, informative_names, len(results))


def parse_qpcr_file(
    file_content: bytes,
    filename: str = "",
) -> list[ParsedRow]:
    """
    解析 qPCR 仪器导出文件 (Excel/CSV), 自动检测仪器类型

    支持仪器: ABI 7500, ABI QuantStudio, 宏石 SLAN, 鲲鹏 Archimed, 雅睿 MA-6000
    支持格式: .xlsx, .xls, .csv

    @param file_content - 文件二进制内容
    @param filename - 文件名 (用于格式检测)
    @returns 解析后的结果列表
    @raises ValueError 无法解析时抛出
    """
    file_ext = _detect_file_extension(filename, file_content)
    logger.info("文件格式检测: extension=%s, filename=%s", file_ext, filename)

    if file_ext == "csv":
        return _parse_csv_file(file_content)

    sheets = _read_excel_sheets(file_content, file_ext)
    if not sheets:
        raise ValueError("Excel 文件无有效工作表")

    instrument = _detect_instrument(sheets)
    logger.info("仪器类型检测: %s", instrument)

    parser_map = {
        INSTRUMENT_ABI_7500: _parse_abi_results_sheet,
        INSTRUMENT_ABI_QS: _parse_abi_results_sheet,
        INSTRUMENT_KUNPENG: _parse_kunpeng_sheet,
        INSTRUMENT_YARUI: _parse_yarui_sheet,
    }

    parser = parser_map.get(instrument)
    results: list[ParsedRow] = []
    generic_results: list[ParsedRow] = []

    if parser is not None:
        results = parser(sheets)
    generic_results = _parse_generic_excel(sheets)

    if generic_results:
        instrument_score = _score_parsed_results(results)
        generic_score = _score_parsed_results(generic_results)
        if generic_score > instrument_score:
            logger.info(
                "通用解析结果更完整, 使用通用解析: instrument_score=%s, generic_score=%s",
                instrument_score,
                generic_score,
            )
            results = generic_results

    if not results:
        raise ValueError(
            "未在文件中找到有效的 Ct/Cq 数据, "
            "请确认文件来源于受支持的 qPCR 仪器"
        )

    logger.info("解析完成: instrument=%s, records=%d", instrument, len(results))
    return results


def _detect_file_extension(filename: str, content: bytes) -> str:
    """根据文件名和内容检测文件格式"""
    lower = filename.lower()
    if lower.endswith(".csv"):
        return "csv"
    if lower.endswith(".xls") and not lower.endswith(".xlsx"):
        return "xls"
    if lower.endswith(".xlsx"):
        return "xlsx"

    if content[:4] == b"\xd0\xcf\x11\xe0":
        return "xls"
    if content[:2] == b"PK":
        return "xlsx"
    if content[:3] == b"\xef\xbb\xbf" or _looks_like_csv(content):
        return "csv"

    return "xlsx"


def _looks_like_csv(content: bytes) -> bool:
    """检查内容是否像 CSV 格式"""
    try:
        head = content[:2000].decode("utf-8", errors="replace")
        lines = head.split("\n")
        if len(lines) < 2:
            return False
        comma_counts = [line.count(",") for line in lines[:5] if line.strip()]
        return len(comma_counts) > 0 and all(c > 0 for c in comma_counts)
    except Exception:
        return False


def _read_excel_sheets(
    content: bytes, file_ext: str,
) -> dict[str, list[list[object]]]:
    """
    读取 Excel 文件所有工作表为 {sheet_name: [[row_values], ...]} 格式

    @param content - 文件二进制内容
    @param file_ext - 文件扩展名 ("xls" 或 "xlsx")
    @returns 工作表名到行数据的映射
    """
    sheets: dict[str, list[list[object]]] = {}

    if file_ext == "xls":
        sheets = _read_xls_sheets(content)
    else:
        sheets = _read_xlsx_sheets(content)

    return sheets


def _read_xls_sheets(content: bytes) -> dict[str, list[list[object]]]:
    """使用 xlrd 读取 .xls 文件"""
    try:
        import xlrd
    except ImportError as exc:
        raise ValueError("缺少 xlrd 库, 无法解析 .xls 文件") from exc

    workbook = xlrd.open_workbook(file_contents=content)
    sheets: dict[str, list[list[object]]] = {}

    for sheet_name in workbook.sheet_names():
        sheet = workbook.sheet_by_name(sheet_name)
        rows: list[list[object]] = []
        for row_idx in range(sheet.nrows):
            row_values = sheet.row_values(row_idx)
            rows.append(row_values)
        sheets[sheet_name] = rows

    return sheets


def _read_xlsx_sheets(content: bytes) -> dict[str, list[list[object]]]:
    """使用 openpyxl 读取 .xlsx 文件"""
    from openpyxl import load_workbook

    workbook = load_workbook(
        filename=io.BytesIO(content),
        read_only=True,
        data_only=True,
    )
    sheets: dict[str, list[list[object]]] = {}

    try:
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            rows: list[list[object]] = []
            for row in sheet.iter_rows(values_only=True):
                rows.append(list(row))
            sheets[sheet_name] = rows
    finally:
        workbook.close()

    return sheets


def _detect_instrument(
    sheets: dict[str, list[list[object]]],
) -> str:
    """
    根据工作表名称和元数据内容检测仪器类型

    @returns 仪器标识符常量
    """
    sheet_names = set(sheets.keys())
    sheet_names_lower = {s.lower() for s in sheet_names}

    if "Data&Graph" in sheet_names or "Protocol&Plate" in sheet_names:
        return INSTRUMENT_YARUI

    if "结果" in sheet_names and "运行信息" in sheet_names:
        return INSTRUMENT_KUNPENG

    if "results" in sheet_names_lower:
        results_key = _find_sheet_key(sheets, "results")
        if results_key is not None:
            return _detect_abi_subtype(sheets[results_key])

    return INSTRUMENT_UNKNOWN


def _find_sheet_key(
    sheets: dict[str, list[list[object]]], target_lower: str,
) -> Optional[str]:
    """查找匹配名称的工作表 key (大小写不敏感)"""
    for key in sheets:
        if key.lower() == target_lower:
            return key
    return None


def _detect_abi_subtype(rows: list[list[object]]) -> str:
    """区分 ABI 7500 和 QuantStudio"""
    for row in rows[:50]:
        for cell in row:
            cell_str = str(cell).lower() if cell is not None else ""
            if "quantstudio" in cell_str:
                return INSTRUMENT_ABI_QS
            if "sds7500" in cell_str or "7500" in cell_str:
                return INSTRUMENT_ABI_7500
    return INSTRUMENT_ABI_QS


def _normalize_ct_value(raw_value: object) -> Optional[float]:
    """
    将 Ct/Cq 原始值统一转换为 float

    处理: "Undetermined", "NoCt", "NoCq", "-", 空值, 数值等
    """
    if raw_value is None:
        return None

    if isinstance(raw_value, (int, float)):
        if math.isnan(raw_value) or math.isinf(raw_value):
            return None
        return float(raw_value)

    text = str(raw_value).strip().lower()
    if text in NO_CT_MARKERS:
        return None

    try:
        val = float(text)
        if math.isnan(val) or math.isinf(val):
            return None
        return val
    except (ValueError, TypeError):
        return None


def _normalize_header(cell_value: object) -> str:
    """标准化表头字符串 (小写、去空格、处理西里尔字母)"""
    if cell_value is None:
        return ""
    text = str(cell_value).strip().lower()
    text = text.replace("\u0442", "t")
    text = text.replace("\u0421", "c").replace("\u0441", "c")
    text = text.replace(" ", "_")
    return text


def _find_header_row_index(
    rows: list[list[object]],
    required_patterns: list[str],
    max_search: int = 60,
    min_non_empty: int = 4,
) -> Optional[int]:
    """
    在行列表中搜索包含指定模式的表头行

    @param required_patterns - 至少一个必须匹配的模式列表
    @param max_search - 最多搜索前 N 行
    @param min_non_empty - 表头行最少非空单元格数量 (过滤元数据行)
    @returns 表头行索引 (0-based), 未找到返回 None
    """
    for row_idx, row in enumerate(rows[:max_search]):
        non_empty = sum(
            1 for cell in row
            if cell is not None and str(cell).strip()
        )
        if non_empty < min_non_empty:
            continue

        normalized = [_normalize_header(cell) for cell in row]
        for pattern in required_patterns:
            if any(pattern in col for col in normalized):
                return row_idx
    return None


def _build_column_index(
    header_row: list[object],
    column_defs: dict[str, list[str]],
) -> dict[str, int]:
    """
    构建列名到列索引的映射

    @param header_row - 表头行
    @param column_defs - {输出字段名: [可能的列头模式]}
    @returns {字段名: 列索引}
    """
    normalized = [_normalize_header(cell) for cell in header_row]
    col_map: dict[str, int] = {}

    for field_name, patterns in column_defs.items():
        for col_idx, col_header in enumerate(normalized):
            if any(p in col_header for p in patterns):
                col_map[field_name] = col_idx
                break

    return col_map


def _safe_str(value: object) -> str:
    """安全地将值转为字符串, 处理 None 和 NaN"""
    if value is None:
        return ""
    if isinstance(value, float) and math.isnan(value):
        return ""
    return str(value).strip()


def _build_combination_name(
    sample_name: str, channel: str,
) -> str:
    """
    构建 combination_name

    使用 channel 作为主标识, 如果有有效 sample_name 则前缀
    """
    if sample_name and sample_name != channel:
        return f"{sample_name}_{channel}"
    return channel


def _is_valid_well(well: str) -> bool:
    """
    检查是否为有效的孔位标识 (A1-H12, 或纯数字孔位)

    有效格式: A1, B12, H08, 1, 2, 16 等
    """
    if not well:
        return False
    well = well.strip()
    if well.isdigit():
        return True
    if len(well) < 2 or len(well) > 3:
        return False
    return well[0].upper() in "ABCDEFGHIJKLMNOP" and well[1:].isdigit()


def _parse_abi_results_sheet(
    sheets: dict[str, list[list[object]]],
) -> list[ParsedRow]:
    """
    解析 ABI 7500 / QuantStudio Results 工作表

    ABI 7500 表头: Well, Sample Name, Target Name, Task, Reporter, Quencher, Ct, ...
    ABI QS 表头: Well, Well Position, Sample Name, Target Name, Task, Reporter, Quencher, CT, ...
    """
    sheet_key = _find_sheet_key(sheets, "results")
    if sheet_key is None:
        return []

    rows = sheets[sheet_key]
    ct_patterns = ["ct", "c\u0442"]
    header_idx = _find_header_row_index(rows, ct_patterns)
    if header_idx is None:
        return []

    header = rows[header_idx]
    col_map = _build_column_index(header, {
        "well_position": ["well_position"],
        "well": ["well"],
        "sample_name": ["sample_name"],
        "target": ["target_name", "target"],
        "ct": ["ct", "c\u0442"],
    })

    ct_col = col_map.get("ct")
    if ct_col is None:
        return []

    well_col = col_map.get("well_position") or col_map.get("well")
    sample_col = col_map.get("sample_name")
    target_col = col_map.get("target")

    results: list[ParsedRow] = []
    for row in rows[header_idx + 1:]:
        if len(row) <= ct_col:
            continue

        well_raw = _safe_str(row[well_col]) if well_col is not None and well_col < len(row) else ""
        well = well_raw

        if well_col is not None and well_col < len(row):
            raw_val = row[well_col]
            if isinstance(raw_val, (int, float)) and not isinstance(raw_val, bool):
                well = ""

        if well and not _is_valid_well(well):
            continue

        ct_value = _normalize_ct_value(row[ct_col])
        sample = _safe_str(row[sample_col]) if sample_col is not None and sample_col < len(row) else ""
        target = _safe_str(row[target_col]) if target_col is not None and target_col < len(row) else ""

        if not well and not target and ct_value is None:
            continue

        combination = target if target else well
        display_name = sample if sample else well

        results.append({
            "combination_name": combination,
            "concentration": "",
            "ct_value": ct_value,
            "well_position": well,
            "sample_name": display_name,
        })

    logger.info("ABI 解析: %d 条记录", len(results))
    return results


def _parse_csv_file(file_content: bytes) -> list[ParsedRow]:
    """
    解析 CSV 格式文件 (主要针对宏石 SLAN 导出)

    宏石 CSV 特征:
    - UTF-8 BOM 编码
    - 前 12 行为元数据 (实验名称, 开始时间, etc.)
    - 第 13 行为表头: 反应孔, 项目, 样本名称, 管号, 管名, 通道, 染料, 目标, 颜色, 类型, 属性, 复管编号, Ct, ...
    - 数据行列数可变 (末尾有扩增曲线数据)
    """
    text = _decode_text(file_content)
    lines = text.splitlines()

    header_idx = _find_csv_header(lines)
    if header_idx is None:
        raise ValueError("CSV 文件中未找到有效表头 (需要包含 Ct 列)")

    header_fields = _split_csv_line(lines[header_idx])
    col_map = _build_csv_column_index(header_fields)

    ct_col = col_map.get("ct")
    if ct_col is None:
        raise ValueError("CSV 文件中未找到 Ct/Cq 列")

    well_col = col_map.get("well")
    project_col = col_map.get("project")
    sample_col = col_map.get("sample_name")
    channel_col = col_map.get("channel")
    target_col = col_map.get("target")

    results: list[ParsedRow] = []
    for line_idx in range(header_idx + 1, len(lines)):
        line = lines[line_idx].strip()
        if not line:
            continue

        fields = _split_csv_line(line)
        if len(fields) <= ct_col:
            continue

        ct_value = _normalize_ct_value(fields[ct_col])
        well = fields[well_col] if well_col is not None and well_col < len(fields) else ""
        project = fields[project_col] if project_col is not None and project_col < len(fields) else ""
        sample = fields[sample_col] if sample_col is not None and sample_col < len(fields) else ""
        channel = fields[channel_col] if channel_col is not None and channel_col < len(fields) else ""
        target = fields[target_col] if target_col is not None and target_col < len(fields) else ""

        if not well and ct_value is None:
            continue

        combo_channel = target if target else channel
        combo_prefix = project if project else sample
        combination = _build_combination_name(combo_prefix, combo_channel) if combo_channel else well

        results.append({
            "combination_name": combination,
            "concentration": "",
            "ct_value": ct_value,
            "well_position": well.strip(),
            "sample_name": sample.strip(),
        })

    logger.info("宏石 CSV 解析: %d 条记录", len(results))
    return results


def _decode_text(content: bytes) -> str:
    """解码文本内容, 支持 UTF-8 BOM 和 GBK"""
    for encoding in ["utf-8-sig", "utf-8", "gbk", "gb18030", "latin-1"]:
        try:
            return content.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return content.decode("latin-1")


def _find_csv_header(lines: list[str]) -> Optional[int]:
    """在 CSV 行列表中搜索表头行"""
    ct_keywords = {"ct", "cq", "ct值", "cq值"}
    for idx, line in enumerate(lines[:30]):
        lower = line.lower()
        for keyword in ct_keywords:
            if keyword in lower.split(","):
                return idx
            if f",{keyword}," in f",{lower},":
                return idx
    return None


def _split_csv_line(line: str) -> list[str]:
    """解析 CSV 行, 处理引号"""
    reader = csv.reader(io.StringIO(line))
    for row in reader:
        return [f.strip() for f in row]
    return []


def _build_csv_column_index(header_fields: list[str]) -> dict[str, int]:
    """为 CSV 表头构建列索引"""
    col_map: dict[str, int] = {}
    mapping = {
        "well": ["反应孔", "well", "孔位", "孔"],
        "project": ["项目", "project"],
        "sample_name": ["样本名称", "sample_name", "sample", "样本"],
        "channel": ["通道", "channel"],
        "target": ["目标", "target", "染料", "reporter"],
        "ct": ["ct", "cq", "ct值", "cq值"],
    }

    for field_name, patterns in mapping.items():
        for col_idx, header in enumerate(header_fields):
            normalized = header.strip().lower()
            if normalized in patterns:
                col_map[field_name] = col_idx
                break

    return col_map


def _parse_kunpeng_sheet(
    sheets: dict[str, list[list[object]]],
) -> list[ParsedRow]:
    """
    解析鲲鹏 Archimed 导出文件

    特征:
    - 工作表 "结果" 包含主数据
    - 前 24 行为元数据 (仪器型号, 序列号, etc.)
    - 表头行包含: #, 孔, 样本名称, 检测项目, 检测类型, 荧光染料, Cq, ...
    """
    sheet_key = None
    for key in sheets:
        if key == "结果":
            sheet_key = key
            break

    if sheet_key is None:
        return []

    rows = sheets[sheet_key]
    header_idx = _find_header_row_index(
        rows, ["cq", "ct"],
    )
    if header_idx is None:
        return []

    header = rows[header_idx]
    col_map = _build_column_index(header, {
        "well": ["孔", "well", "反应孔位置"],
        "sample_name": ["样本名称", "sample_name"],
        "target": ["检测项目", "target_name", "target"],
        "dye": ["荧光染料", "reporter", "dye"],
        "ct": ["cq", "ct"],
    })

    ct_col = col_map.get("ct")
    if ct_col is None:
        return []

    well_col = col_map.get("well")
    sample_col = col_map.get("sample_name")
    target_col = col_map.get("target")
    dye_col = col_map.get("dye")

    results: list[ParsedRow] = []
    for row in rows[header_idx + 1:]:
        if len(row) <= ct_col:
            continue

        ct_value = _normalize_ct_value(row[ct_col])
        well = _safe_str(row[well_col]) if well_col is not None and well_col < len(row) else ""
        sample = _safe_str(row[sample_col]) if sample_col is not None and sample_col < len(row) else ""
        target = _safe_str(row[target_col]) if target_col is not None and target_col < len(row) else ""
        dye = _safe_str(row[dye_col]) if dye_col is not None and dye_col < len(row) else ""

        if not well and ct_value is None:
            continue

        channel = target if target else dye
        combination = channel if channel else well

        results.append({
            "combination_name": combination,
            "concentration": "",
            "ct_value": ct_value,
            "well_position": well,
            "sample_name": sample,
        })

    logger.info("鲲鹏 Archimed 解析: %d 条记录", len(results))
    return results


def _parse_yarui_sheet(
    sheets: dict[str, list[list[object]]],
) -> list[ParsedRow]:
    """
    解析雅睿 MA-6000 导出文件

    特征:
    - 工作表 "Data&Graph" 包含主数据
    - 第 0 行: "Data"
    - 第 1 行: 表头 Well, Item, Reporter, S_Name, S_Type, Ct, Mean Ct, StdDev Ct, Quantity, Target
    - 无 Ct 标记: "-" (短横线)
    """
    sheet_key = None
    for key in sheets:
        if key == "Data&Graph":
            sheet_key = key
            break

    if sheet_key is None:
        return []

    rows = sheets[sheet_key]
    header_idx = _find_header_row_index(rows, ["ct", "cq"])
    if header_idx is None:
        return []

    header = rows[header_idx]
    col_map = _build_column_index(header, {
        "well": ["well"],
        "item": ["item"],
        "reporter": ["reporter"],
        "sample_name": ["s_name", "sample_name", "sample"],
        "target": ["target"],
        "ct": ["ct"],
    })

    ct_col = col_map.get("ct")
    if ct_col is None:
        return []

    well_col = col_map.get("well")
    item_col = col_map.get("item")
    reporter_col = col_map.get("reporter")
    sample_col = col_map.get("sample_name")
    target_col = col_map.get("target")

    results: list[ParsedRow] = []
    for row in rows[header_idx + 1:]:
        if len(row) <= ct_col:
            continue

        well = _safe_str(row[well_col]) if well_col is not None and well_col < len(row) else ""

        if well and not _is_valid_well(well):
            continue

        ct_value = _normalize_ct_value(row[ct_col])
        item = _safe_str(row[item_col]) if item_col is not None and item_col < len(row) else ""
        reporter = _safe_str(row[reporter_col]) if reporter_col is not None and reporter_col < len(row) else ""
        sample = _safe_str(row[sample_col]) if sample_col is not None and sample_col < len(row) else ""
        target = _safe_str(row[target_col]) if target_col is not None and target_col < len(row) else ""

        if not well and ct_value is None:
            continue

        channel = reporter if reporter else target
        combination = channel if channel else well

        results.append({
            "combination_name": combination,
            "concentration": "",
            "ct_value": ct_value,
            "well_position": well,
            "sample_name": item if item else sample,
        })

    logger.info("雅睿 MA-6000 解析: %d 条记录", len(results))
    return results


def _parse_generic_excel(
    sheets: dict[str, list[list[object]]],
) -> list[ParsedRow]:
    """
    通用 Excel 解析 (兜底策略)

    遍历所有工作表, 搜索包含 Ct/Cq 列的表头, 提取数据
    """
    all_results: list[ParsedRow] = []

    ct_search_patterns = ["ct", "cq", "ct值", "cq值", "c\u0442"]

    for sheet_name, rows in sheets.items():
        header_idx = _find_header_row_index(rows, ct_search_patterns)
        if header_idx is None:
            continue

        header = rows[header_idx]
        col_map = _build_column_index(header, {
            "well": ["well", "well_position", "孔", "反应孔", "反应孔位置"],
            "sample_name": [
                "sample_name", "sample", "样本名称", "样本",
                "combination", "combination_name", "name",
                "item", "s_name",
            ],
            "target": [
                "target_name", "target", "检测项目", "目标",
                "reporter", "染料", "荧光染料", "dye",
            ],
            "concentration": [
                "concentration", "conc", "dilution", "copies",
                "template", "浓度",
            ],
            "ct": ["ct", "cq", "ct值", "cq值", "c\u0442"],
        })

        ct_col = col_map.get("ct")
        if ct_col is None:
            continue

        well_col = col_map.get("well")
        sample_col = col_map.get("sample_name")
        target_col = col_map.get("target")
        conc_col = col_map.get("concentration")

        for row in rows[header_idx + 1:]:
            if len(row) <= ct_col:
                continue

            ct_value = _normalize_ct_value(row[ct_col])
            well = _safe_str(row[well_col]) if well_col is not None and well_col < len(row) else ""
            sample = _safe_str(row[sample_col]) if sample_col is not None and sample_col < len(row) else ""
            target = _safe_str(row[target_col]) if target_col is not None and target_col < len(row) else ""
            conc = _safe_str(row[conc_col]) if conc_col is not None and conc_col < len(row) else ""

            if not well and not sample and not target and ct_value is None:
                continue

            combo = sample if sample else target
            if not combo:
                combo = well

            all_results.append({
                "combination_name": combo,
                "concentration": conc,
                "ct_value": ct_value,
                "well_position": well,
                "sample_name": sample if sample else target,
            })

        logger.info("通用解析 Sheet '%s': %d 条记录", sheet_name, len(all_results))

    return all_results
