import re
from typing import List, Optional


def _preprocess(text: str) -> str:
    """清理连续空白符，提升向量质量。"""
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    text = re.sub(r"\t{2,}", "\t", text)
    return text.strip()


def _sliding_window(text: str, max_length: int, overlap_length: int) -> List[str]:
    """基于滑动窗口对纯文本进行分块。"""
    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_length, len(text))
        chunks.append(text[start:end])
        if end >= len(text):
            break
        next_start = end - overlap_length
        # 保证至少前进一个字符，防止死循环
        if next_start <= start:
            next_start = start + 1
        start = next_start
    return chunks


def split_text(
    text: str,
    max_length: int = 500,
    overlap_length: int = 50,
    delimiter: Optional[str] = None,
    enable_preprocessing: bool = True,
) -> List[str]:
    """
    将长文本分割为多个分块。

    策略：
    1. 若指定 delimiter，优先按分隔符聚合段落，超长时再用滑动窗口细分。
    2. 否则直接使用滑动窗口。
    """
    if enable_preprocessing:
        text = _preprocess(text)

    if not text:
        return []

    if len(text) <= max_length:
        return [text]

    if delimiter:
        segments = text.split(delimiter)
        chunks: List[str] = []
        current = ""

        for seg in segments:
            candidate = f"{current}{delimiter}{seg}" if current else seg
            if len(candidate) > max_length and current:
                # 保存当前块（若超长则细分）
                if len(current) > max_length:
                    chunks.extend(_sliding_window(current, max_length, overlap_length))
                else:
                    chunks.append(current)
                # 用重叠区域开始下一块
                overlap = current[-overlap_length:] if overlap_length > 0 else ""
                current = f"{overlap}{seg}" if overlap else seg
            else:
                current = candidate

        if current:
            if len(current) > max_length:
                chunks.extend(_sliding_window(current, max_length, overlap_length))
            else:
                chunks.append(current)

        return [c for c in chunks if c.strip()]

    return _sliding_window(text, max_length, overlap_length)
