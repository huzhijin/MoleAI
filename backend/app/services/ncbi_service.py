"""
功能：NCBI 核酸序列下载服务
作用：通过 Biopython Entrez 接口搜索和下载病原体基因序列
创建时间：2026-02-26
最后修改：2026-02-27
"""

import logging
import ssl
import time

from Bio import Entrez

from app.config import settings
from app.services.pathogen_aliases import resolve_pathogen_name

logger = logging.getLogger(__name__)

ENTREZ_RATE_LIMIT_SECONDS = 0.34

_ssl_context_patched = False


def _patch_ssl_for_entrez() -> None:
    """
    为 Biopython Entrez 请求禁用 SSL 证书验证。
    某些网络环境 (代理/防火墙) 会导致 NCBI HTTPS 连接的 SSL 证书链校验失败,
    此补丁使用不验证证书的 SSL 上下文作为 urllib 默认上下文。
    """
    global _ssl_context_patched
    if _ssl_context_patched:
        return
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ssl._create_default_https_context = lambda: ctx
    _ssl_context_patched = True
    logger.info("已为 NCBI Entrez 请求禁用 SSL 证书验证")


def _configure_entrez() -> None:
    """配置 Entrez 认证信息"""
    _patch_ssl_for_entrez()
    Entrez.email = settings.ncbi_email or "moleai@example.com"
    if settings.ncbi_api_key:
        Entrez.api_key = settings.ncbi_api_key


def _build_search_term(pathogen: str, gene: str) -> str:
    """
    构建 NCBI Entrez 搜索表达式。
    优先搜索 mRNA / CDS 类型的记录以获取基因级别序列,
    避免返回完整基因组 (通常几百万 bp, 不适合引物设计)。
    限制长度在 100-10000 bp 范围, 排除 WGS/genome 类型记录。
    """
    return (
        f'"{pathogen}"[Organism] AND {gene}[Gene] '
        f'AND 100:10000[Sequence Length] '
        f'NOT genome[Title] NOT "whole genome"[Title] NOT chromosome[Title]'
    )


def _search_ids(term: str, max_results: int) -> list[str]:
    """
    在 NCBI nucleotide 数据库中搜索匹配的序列 ID

    @param term - Entrez 搜索表达式
    @param max_results - 最大返回数量
    @returns 匹配的序列 ID 列表
    @raises ConnectionError 网络请求失败时抛出
    """
    try:
        handle = Entrez.esearch(
            db="nucleotide",
            term=term,
            retmax=max_results,
        )
        record = Entrez.read(handle)
        handle.close()
    except OSError as exc:
        raise ConnectionError(f"NCBI esearch 网络请求失败: {exc}") from exc

    id_list: list[str] = list(record.get("IdList", []))
    logger.info("NCBI esearch 返回 %d 条结果, term=%s", len(id_list), term)
    return id_list


def _fetch_fasta(id_list: list[str]) -> str:
    """
    批量下载 FASTA 格式序列数据

    @param id_list - NCBI 序列 ID 列表
    @returns FASTA 格式文本
    @raises ConnectionError 网络请求失败时抛出
    """
    try:
        handle = Entrez.efetch(
            db="nucleotide",
            id=id_list,
            rettype="fasta",
            retmode="text",
        )
        fasta_text: str = handle.read()
        handle.close()
    except OSError as exc:
        raise ConnectionError(f"NCBI efetch 网络请求失败: {exc}") from exc

    return fasta_text


def _parse_fasta_records(fasta_text: str) -> list[dict[str, str | int]]:
    """
    解析 FASTA 文本为结构化序列列表

    @param fasta_text - FASTA 格式原始文本
    @returns 序列字典列表
    """
    sequences: list[dict[str, str | int]] = []

    def append_record(header: str | None, seq_lines: list[str]) -> None:
        if not header:
            return

        sequence = "".join(seq_lines).replace(" ", "").upper()
        if not sequence:
            return

        accession = header.split(" ", 1)[0].strip()
        sequences.append(
            {
                "accession": accession,
                "organism": _extract_organism(header),
                "description": header,
                "sequence": sequence,
                "length": len(sequence),
            }
        )

    current_header: str | None = None
    current_sequence_lines: list[str] = []

    for raw_line in fasta_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(">"):
            append_record(current_header, current_sequence_lines)
            current_header = line[1:].strip()
            current_sequence_lines = []
        else:
            current_sequence_lines.append(line)

    append_record(current_header, current_sequence_lines)
    return sequences


def _extract_organism(description: str) -> str:
    """
    从 FASTA 描述行中提取物种名称

    FASTA 描述格式通常为: "ACCESSION ORGANISM GENE description"
    尝试提取第一个逗号前、accession 后的部分作为物种名
    """
    parts = description.split(" ", 1)
    if len(parts) < 2:
        return ""
    remainder = parts[1]
    comma_idx = remainder.find(",")
    if comma_idx != -1:
        return remainder[:comma_idx].strip()
    return remainder.strip()


def search_and_fetch(
    pathogen: str,
    gene: str,
    max_results: int = 50,
) -> list[dict[str, str | int]]:
    """
    搜索并下载 NCBI 核酸序列

    @param pathogen - 病原体名称 (例如 "Mycobacterium tuberculosis")
    @param gene - 基因名称 (例如 "rpoB")
    @param max_results - 最大下载序列数
    @returns 序列字典列表, 每项包含 accession/organism/description/sequence/length
    @raises ValueError 参数无效时抛出
    @raises ConnectionError 网络请求失败时抛出
    """
    if not pathogen or not pathogen.strip():
        raise ValueError("pathogen 参数不能为空")
    if not gene or not gene.strip():
        raise ValueError("gene 参数不能为空")
    if max_results < 1:
        raise ValueError("max_results 必须大于 0")

    _configure_entrez()

    raw_pathogen = pathogen.strip()
    resolved_pathogen, was_mapped = resolve_pathogen_name(raw_pathogen)
    if was_mapped:
        logger.info(
            "病原体名称别名解析成功: input=%s, resolved=%s",
            raw_pathogen,
            resolved_pathogen,
        )

    term = _build_search_term(resolved_pathogen, gene.strip())
    logger.info("开始 NCBI 序列搜索, term=%s, max_results=%d", term, max_results)

    id_list = _search_ids(term, max_results)
    if not id_list:
        logger.info("未找到匹配序列, term=%s", term)
        return []

    time.sleep(ENTREZ_RATE_LIMIT_SECONDS)

    fasta_text = _fetch_fasta(id_list)
    sequences = _parse_fasta_records(fasta_text)

    logger.info("成功下载并解析 %d 条序列", len(sequences))
    return sequences
