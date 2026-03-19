"""
功能：病原体名称别名解析
作用：将常见中文名/缩写统一转换为适合 NCBI 检索的标准英文学名
创建时间：2026-03-19
最后修改：2026-03-19
"""

import re
import unicodedata

ALIAS_TO_CANONICAL: dict[str, str] = {
    "大肠杆菌": "Escherichia coli",
    "大肠埃希菌": "Escherichia coli",
    "埃希氏大肠杆菌": "Escherichia coli",
    "ecoli": "Escherichia coli",
    "e.coli": "Escherichia coli",
    "金黄色葡萄球菌": "Staphylococcus aureus",
    "金葡菌": "Staphylococcus aureus",
    "鲍曼不动杆菌": "Acinetobacter baumannii",
    "肺炎克雷伯菌": "Klebsiella pneumoniae",
    "铜绿假单胞菌": "Pseudomonas aeruginosa",
    "结核分枝杆菌": "Mycobacterium tuberculosis",
    "沙门氏菌": "Salmonella enterica",
    "沙门菌": "Salmonella enterica",
    "单核细胞增生李斯特菌": "Listeria monocytogenes",
    "副溶血弧菌": "Vibrio parahaemolyticus",
    "霍乱弧菌": "Vibrio cholerae",
    "嗜水气单胞菌": "Aeromonas hydrophila",
    "气单胞菌": "Aeromonas",
    "幽门螺杆菌": "Helicobacter pylori",
    "白色念珠菌": "Candida albicans",
    "白假丝酵母": "Candida albicans",
    "新冠病毒": "Severe acute respiratory syndrome coronavirus 2",
    "新型冠状病毒": "Severe acute respiratory syndrome coronavirus 2",
    "sarscov2": "Severe acute respiratory syndrome coronavirus 2",
    "sars-cov-2": "Severe acute respiratory syndrome coronavirus 2",
    "甲型流感病毒": "Influenza A virus",
    "流感a病毒": "Influenza A virus",
    "乙型流感病毒": "Influenza B virus",
    "乙肝病毒": "Hepatitis B virus",
}


def _normalize_input(value: str) -> str:
    """规范化输入文本，便于做别名匹配"""
    normalized = unicodedata.normalize("NFKC", value).strip()
    return re.sub(r"\s+", " ", normalized)


def _alias_key(value: str) -> str:
    """生成别名索引键，忽略大小写、空格和常见分隔符差异"""
    compact = _normalize_input(value).lower()
    compact = compact.replace(" ", "")
    compact = compact.replace("_", "")
    compact = compact.replace("-", "")
    compact = compact.replace(".", "")
    return compact


def _contains_cjk(value: str) -> bool:
    """判断文本是否包含中文字符"""
    return any("\u4e00" <= char <= "\u9fff" for char in value)


_ALIAS_INDEX = {_alias_key(alias): canonical for alias, canonical in ALIAS_TO_CANONICAL.items()}
_CJK_ALIAS_KEYS = sorted(
    [
        (_alias_key(alias), canonical)
        for alias, canonical in ALIAS_TO_CANONICAL.items()
        if _contains_cjk(alias)
    ],
    key=lambda item: len(item[0]),
    reverse=True,
)


def resolve_pathogen_name(name: str) -> tuple[str, bool]:
    """
    解析病原体名称为标准检索名

    @returns (resolved_name, was_mapped)
    """
    normalized = _normalize_input(name)
    if not normalized:
        return "", False

    key = _alias_key(normalized)
    if key in _ALIAS_INDEX:
        return _ALIAS_INDEX[key], True

    if _contains_cjk(normalized):
        for alias_key, canonical in _CJK_ALIAS_KEYS:
            if alias_key in key:
                return canonical, True

    return normalized, False


def supports_chinese_alias(name: str) -> bool:
    """判断中文名称是否可被当前别名表识别"""
    resolved, was_mapped = resolve_pathogen_name(name)
    return bool(resolved) and was_mapped
