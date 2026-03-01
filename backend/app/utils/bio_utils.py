"""
功能：生物信息学工具函数
作用：提供序列分析、Tm 计算等通用工具
创建时间：2026-02-26
最后修改：2026-02-26
"""
import math


DEGENERATE_BASES = {
    "R": ["A", "G"],
    "Y": ["C", "T"],
    "W": ["A", "T"],
    "S": ["G", "C"],
    "M": ["A", "C"],
    "K": ["G", "T"],
    "B": ["C", "G", "T"],
    "D": ["A", "G", "T"],
    "H": ["A", "C", "T"],
    "V": ["A", "C", "G"],
    "N": ["A", "C", "G", "T"],
}


def calculate_gc_content(sequence: str) -> float:
    seq = sequence.upper()
    if not seq:
        return 0.0
    gc_count = seq.count("G") + seq.count("C")
    return round(gc_count / len(seq) * 100, 1)


def calculate_tm_basic(sequence: str) -> float:
    seq = sequence.upper()
    length = len(seq)
    if length == 0:
        return 0.0

    a_count = seq.count("A")
    t_count = seq.count("T")
    g_count = seq.count("G")
    c_count = seq.count("C")

    if length < 14:
        return (a_count + t_count) * 2 + (g_count + c_count) * 4
    return 64.9 + 41 * (g_count + c_count - 16.4) / length


def count_ambiguous_bases(sequence: str) -> int:
    seq = sequence.upper()
    standard = set("ATCG")
    return sum(1 for base in seq if base not in standard)


def ambiguous_ratio(sequence: str) -> float:
    if not sequence:
        return 0.0
    return count_ambiguous_bases(sequence) / len(sequence)


def reverse_complement(sequence: str) -> str:
    complement_map = str.maketrans(
        "ATCGRYWSMKBDHVNatcgrywsmkbdhvn",
        "TAGCYRWSKMVHDBNtagcyrwskmvhdbn",
    )
    return sequence.translate(complement_map)[::-1]


def has_start_codon(sequence: str, search_range: int = 100) -> bool:
    seq = sequence.upper()[:search_range]
    return "ATG" in seq


def check_homopolymer(sequence: str, max_run: int = 4) -> bool:
    seq = sequence.upper()
    for i in range(len(seq) - max_run + 1):
        if len(set(seq[i : i + max_run])) == 1:
            return True
    return False


def simple_linear_regression(
    x: list[float], y: list[float]
) -> tuple[float, float, float]:
    n = len(x)
    if n < 2:
        return 0.0, 0.0, 0.0

    sum_x = sum(x)
    sum_y = sum(y)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y))
    sum_x2 = sum(xi * xi for xi in x)
    sum_y2 = sum(yi * yi for yi in y)

    denom = n * sum_x2 - sum_x * sum_x
    if abs(denom) < 1e-10:
        return 0.0, 0.0, 0.0

    slope = (n * sum_xy - sum_x * sum_y) / denom
    intercept = (sum_y - slope * sum_x) / n

    ss_res = sum((yi - (slope * xi + intercept)) ** 2 for xi, yi in zip(x, y))
    mean_y = sum_y / n
    ss_tot = sum((yi - mean_y) ** 2 for yi in y)

    r_squared = 1 - ss_res / ss_tot if abs(ss_tot) > 1e-10 else 0.0

    return slope, intercept, r_squared
