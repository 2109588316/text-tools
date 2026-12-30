"""中文文本统计命令行小工具。"""

from .core import (
    TextStats,
    analyze_text,
    count_chinese_chars,
    count_english_words,
    count_lines,
    count_numbers,
    count_paragraphs,
    count_punctuation,
    count_top_words,
)

__all__ = [
    "TextStats",
    "analyze_text",
    "count_chinese_chars",
    "count_english_words",
    "count_lines",
    "count_numbers",
    "count_paragraphs",
    "count_punctuation",
    "count_top_words",
]

__version__ = "0.1.0"
