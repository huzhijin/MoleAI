"""
功能：实验数据 Excel 导入服务
作用：解析客户上传的实验记录 Excel，提取结构化数据存入知识库
创建时间：2026-02-26
最后修改：2026-02-26
"""
import io

import openpyxl


def import_experiment_excel(file_content: bytes) -> list[dict]:
    wb = openpyxl.load_workbook(io.BytesIO(file_content), data_only=True)
    entries: list[dict] = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        content = _extract_sheet_content(ws, sheet_name)
        if content.strip():
            entries.append(
                {
                    "pathogen": _detect_pathogen(content),
                    "gene": _detect_gene(content),
                    "entry_type": "experiment_summary",
                    "content": content,
                }
            )

    return entries


def _extract_sheet_content(ws: object, sheet_name: str) -> str:
    lines = [f"Sheet: {sheet_name}"]
    max_row = min(getattr(ws, "max_row", 0) or 0, 200)
    max_col = min(getattr(ws, "max_column", 0) or 0, 20)

    for row in ws.iter_rows(min_row=1, max_row=max_row, max_col=max_col, values_only=True):
        values = [str(v) if v is not None else "" for v in row]
        line = "\t".join(values).strip()
        if line and line != "\t" * (max_col - 1):
            lines.append(line)

    return "\n".join(lines)


def _detect_pathogen(content: str) -> str:
    content_lower = content.lower()
    pathogen_keywords = {
        "aeromonas": "Aeromonas",
        "e.coli": "E.coli",
        "salmonella": "Salmonella",
        "staphylococcus": "Staphylococcus",
    }
    for keyword, name in pathogen_keywords.items():
        if keyword in content_lower:
            return name

    if "rpoB" in content or "rpoD" in content or "ahh1" in content:
        return "Aeromonas"

    return ""


def _detect_gene(content: str) -> str:
    gene_keywords = ["rpoB", "rpoD", "ahh1", "gyrB", "16S", "23S"]
    for gene in gene_keywords:
        if gene in content:
            return gene
    return ""
