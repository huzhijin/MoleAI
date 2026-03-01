"""
功能：序列预处理流水线
作用：清洗和过滤 FASTA 序列, 为后续比对分析做准备
创建时间：2026-02-26
最后修改：2026-02-26
"""

import logging

from Bio.Seq import reverse_complement

logger = logging.getLogger(__name__)

AMBIGUOUS_BASES = set("NRYWSMKBDHV")
START_CODON = "ATG"
CODON_SCAN_FRAMES = (0, 1, 2)


SequenceDict = dict[str, str | int]


def preprocess_sequences(
    sequences: list[SequenceDict],
    min_length: int = 100,
    max_length: int = 10000,
    max_ambiguous_pct: float = 0.05,
) -> dict[str, list[SequenceDict] | dict[str, int]]:
    """
    序列预处理编排器, 按顺序执行全部清洗步骤

    @param sequences - 原始序列字典列表
    @param min_length - 最小序列长度
    @param max_length - 最大序列长度
    @param max_ambiguous_pct - 允许的最大模糊碱基比例
    @returns 包含 valid_sequences 和 stats 的字典
    @raises ValueError 参数无效时抛出
    """
    _validate_preprocess_params(min_length, max_length, max_ambiguous_pct)

    initial_count = len(sequences)
    logger.info("开始序列预处理, 输入 %d 条序列", initial_count)

    current = list(sequences)
    current, length_removed = filter_by_length(current, min_length, max_length)
    current, ambiguous_removed = filter_ambiguous_bases(current, max_ambiguous_pct)
    current, duplicates_removed = deduplicate_sequences(current)
    current = correct_orientation(current)

    stats = _build_stats(
        initial_count, length_removed, ambiguous_removed, duplicates_removed, len(current)
    )
    logger.info("预处理完成, 剩余 %d 条有效序列", len(current))
    return {"valid_sequences": current, "stats": stats}


def _validate_preprocess_params(min_length: int, max_length: int, max_ambiguous_pct: float) -> None:
    """校验预处理参数合法性"""
    if min_length < 0:
        raise ValueError("min_length 不能为负数")
    if max_length < min_length:
        raise ValueError("max_length 不能小于 min_length")
    if not 0.0 <= max_ambiguous_pct <= 1.0:
        raise ValueError("max_ambiguous_pct 必须在 0.0 到 1.0 之间")


def _build_stats(
    initial: int,
    length_removed: int,
    ambiguous_removed: int,
    duplicates_removed: int,
    final: int,
) -> dict[str, int]:
    """构建预处理统计信息"""
    return {
        "initial_count": initial,
        "length_filtered": length_removed,
        "ambiguous_filtered": ambiguous_removed,
        "duplicates_removed": duplicates_removed,
        "final_count": final,
    }


def filter_by_length(
    sequences: list[SequenceDict],
    min_len: int,
    max_len: int,
) -> tuple[list[SequenceDict], int]:
    """
    按长度范围过滤序列

    @param sequences - 序列字典列表
    @param min_len - 最小长度(含)
    @param max_len - 最大长度(含)
    @returns (过滤后列表, 被移除数量)
    """
    filtered = [seq for seq in sequences if min_len <= len(str(seq["sequence"])) <= max_len]
    removed = len(sequences) - len(filtered)
    if removed > 0:
        logger.info("长度过滤: 移除 %d 条序列 (范围 %d-%d)", removed, min_len, max_len)
    return filtered, removed


def filter_ambiguous_bases(
    sequences: list[SequenceDict],
    max_pct: float = 0.05,
) -> tuple[list[SequenceDict], int]:
    """
    过滤模糊碱基超标的序列

    @param sequences - 序列字典列表
    @param max_pct - 允许的最大模糊碱基比例
    @returns (过滤后列表, 被移除数量)
    """
    filtered: list[SequenceDict] = []
    for seq in sequences:
        if _is_ambiguous_within_limit(str(seq["sequence"]), max_pct):
            filtered.append(seq)

    removed = len(sequences) - len(filtered)
    if removed > 0:
        logger.info("模糊碱基过滤: 移除 %d 条序列 (阈值 %.1f%%)", removed, max_pct * 100)
    return filtered, removed


def _is_ambiguous_within_limit(sequence: str, max_pct: float) -> bool:
    """判断序列的模糊碱基比例是否在阈值内"""
    if not sequence:
        return False
    upper_seq = sequence.upper()
    ambiguous_count = sum(1 for base in upper_seq if base in AMBIGUOUS_BASES)
    return (ambiguous_count / len(upper_seq)) <= max_pct


def deduplicate_sequences(
    sequences: list[SequenceDict],
) -> tuple[list[SequenceDict], int]:
    """
    去除完全重复的序列 (大小写不敏感)

    @param sequences - 序列字典列表
    @returns (去重后列表, 被移除数量)
    """
    seen: set[str] = set()
    unique: list[SequenceDict] = []

    for seq in sequences:
        normalized = str(seq["sequence"]).upper()
        if normalized not in seen:
            seen.add(normalized)
            unique.append(seq)

    removed = len(sequences) - len(unique)
    if removed > 0:
        logger.info("去重: 移除 %d 条重复序列", removed)
    return unique, removed


def correct_orientation(
    sequences: list[SequenceDict],
) -> list[SequenceDict]:
    """
    校正序列方向, 确保所有序列朝向一致

    策略: 统计正向和反向互补序列中起始密码子(ATG)的总数,
    以多数方向为基准, 将少数方向的序列翻转

    @param sequences - 序列字典列表
    @returns 方向校正后的序列列表
    """
    if not sequences:
        return []

    forward_total, reverse_total = _count_orientation_votes(sequences)
    majority_is_forward = forward_total >= reverse_total

    logger.info(
        "方向检测: 正向ATG=%d, 反向ATG=%d, 基准方向=%s",
        forward_total,
        reverse_total,
        "forward" if majority_is_forward else "reverse",
    )

    return [_orient_single_sequence(seq, majority_is_forward) for seq in sequences]


def _count_orientation_votes(
    sequences: list[SequenceDict],
) -> tuple[int, int]:
    """统计所有序列在正向和反向上的起始密码子数量"""
    forward_total = 0
    reverse_total = 0
    for seq in sequences:
        seq_str = str(seq["sequence"]).upper()
        fwd, rev = _count_start_codons(seq_str)
        forward_total += fwd
        reverse_total += rev
    return forward_total, reverse_total


def _count_start_codons(sequence: str) -> tuple[int, int]:
    """统计单条序列正向和反向互补中起始密码子(ATG)出现次数"""
    forward_count = _count_atg_in_frames(sequence)
    rev_comp = reverse_complement(sequence)
    reverse_count = _count_atg_in_frames(rev_comp)
    return forward_count, reverse_count


def _count_atg_in_frames(sequence: str) -> int:
    """在三个阅读框中统计 ATG 出现次数"""
    count = 0
    for frame in CODON_SCAN_FRAMES:
        for i in range(frame, len(sequence) - 2, 3):
            if sequence[i : i + 3] == START_CODON:
                count += 1
    return count


def _orient_single_sequence(
    seq: SequenceDict,
    majority_is_forward: bool,
) -> SequenceDict:
    """
    根据多数方向校正单条序列

    如果该序列的方向与多数方向不一致, 则取反向互补
    """
    seq_str = str(seq["sequence"]).upper()
    fwd, rev = _count_start_codons(seq_str)
    is_forward = fwd >= rev

    result = dict(seq)
    if is_forward == majority_is_forward:
        result["orientation"] = "forward"
    else:
        result["sequence"] = reverse_complement(seq_str)
        result["orientation"] = "reversed"

    return result
