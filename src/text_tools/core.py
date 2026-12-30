"""中文文本统计的核心逻辑。"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

import jieba

from .stopwords import CHINESE_STOPWORDS, ENGLISH_STOPWORDS

jieba.setLogLevel(logging.ERROR)

# Unicode 汉字区块：扩展 A、基本区、兼容表意文字、扩展 B-I 及兼容补充区。
HAN_RANGES: tuple[tuple[int, int], ...] = (
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF),
    (0x20000, 0x2A6DF),
    (0x2A700, 0x2EBEF),
    (0x2EBF0, 0x2EE5F),
    (0x2F800, 0x2FA1F),
    (0x30000, 0x323AF),
)

# 英文单词：连续英文字母，词内撇号（含弯撇号）视为同一个词。
ENGLISH_WORD_RE = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")

# 数字：整数、小数或带千分位逗号的数字，如 2026、3.14、1,000.50。
NUMBER_RE = re.compile(r"(?<!\d)(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\d)")


@dataclass(frozen=True)
class TextStats:
    """一段文本的统计结果。"""

    chinese_chars: int
    english_words: int
    numbers: int
    punctuation: int
    lines: int
    paragraphs: int
    top_words: tuple[tuple[str, int], ...] = ()


def _is_han(char: str) -> bool:
    codepoint = ord(char)
    return any(start <= codepoint <= end for start, end in HAN_RANGES)


def _normalize_english_word(word: str) -> str:
    return word.lower().replace("’", "'")


def count_chinese_chars(text: str) -> int:
    """统计汉字字符数。"""
    return sum(1 for char in text if _is_han(char))


def count_english_words(text: str) -> int:
    """统计英文单词数，词内撇号不拆分。"""
    return len(ENGLISH_WORD_RE.findall(text))


def count_numbers(text: str) -> int:
    """统计数字个数，连续数字、小数和千分位数字各算一个。"""
    return len(NUMBER_RE.findall(text))


def count_punctuation(text: str) -> int:
    """按 Unicode 标点类别（P*）逐字符统计中英文标点。"""
    return sum(1 for char in text if unicodedata.category(char).startswith("P"))


def count_lines(text: str) -> int:
    """统计行数，末尾换行不额外算一行，空行计入行数。"""
    return len(text.splitlines())


def count_paragraphs(text: str) -> int:
    """统计段落数，以空行分隔，连续非空行算同一段。"""
    paragraphs = 0
    in_paragraph = False
    for line in text.splitlines():
        if line.strip():
            if not in_paragraph:
                paragraphs += 1
                in_paragraph = True
        else:
            in_paragraph = False
    return paragraphs


def count_top_words(
    text: str,
    top_n: int = 5,
    *,
    use_stopwords: bool = True,
    min_length: int = 1,
) -> tuple[tuple[str, int], ...]:
    """找出出现次数最多的词。

    中文使用 jieba 精确模式分词，英文按单词切分并转为小写；
    结果按出现次数降序排列，次数相同时按词的 Unicode 顺序排列。
    """
    if top_n <= 0:
        return ()

    counts: Counter[str] = Counter()

    for token in jieba.cut(text, cut_all=False, HMM=True):
        token = token.strip()
        if not token or len(token) < min_length:
            continue
        if not all(_is_han(char) for char in token):
            continue
        if use_stopwords and token in CHINESE_STOPWORDS:
            continue
        counts[token] += 1

    for match in ENGLISH_WORD_RE.finditer(text):
        word = _normalize_english_word(match.group(0))
        if len(word) < min_length:
            continue
        if use_stopwords and word in ENGLISH_STOPWORDS:
            continue
        counts[word] += 1

    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return tuple(ranked[:top_n])


def analyze_text(
    text: str,
    *,
    top_n: int = 5,
    use_stopwords: bool = True,
    min_length: int = 1,
) -> TextStats:
    """一次性计算文本的全部统计指标。"""
    return TextStats(
        chinese_chars=count_chinese_chars(text),
        english_words=count_english_words(text),
        numbers=count_numbers(text),
        punctuation=count_punctuation(text),
        lines=count_lines(text),
        paragraphs=count_paragraphs(text),
        top_words=count_top_words(
            text,
            top_n=top_n,
            use_stopwords=use_stopwords,
            min_length=min_length,
        ),
    )
