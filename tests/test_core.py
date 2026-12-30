from __future__ import annotations

import pytest

from text_tools import (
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


class TestChineseChars:
    def test_counts_simplified_and_traditional(self):
        assert count_chinese_chars("你好，世界！Hello 123") == 4
        assert count_chinese_chars("漢字與中文") == 5

    def test_counts_extension_characters(self):
        assert count_chinese_chars("𠀀𠀁") == 2

    def test_ignores_kana_digits_and_punctuation(self):
        assert count_chinese_chars("こんにちは 123，。abc") == 0

    def test_empty(self):
        assert count_chinese_chars("") == 0


class TestEnglishWords:
    def test_basic_words_and_contractions(self):
        assert count_english_words("Hello, world! Don't stop. It's well-known.") == 7

    def test_curly_apostrophe_and_possessive(self):
        assert count_english_words("rock’n’roll and O'Reilly") == 3

    def test_letters_around_digits_and_chinese(self):
        assert count_english_words("Python3 和 C++ 都很好") == 2

    def test_empty(self):
        assert count_english_words("") == 0


class TestNumbers:
    def test_integers_decimals_and_thousands(self):
        text = "2026年，价格是 1,000.50 元，版本 3.14，编号 A-007。"
        assert count_numbers(text) == 4

    def test_comma_without_thousands_is_two_numbers(self):
        assert count_numbers("1,23") == 2

    def test_no_numbers(self):
        assert count_numbers("没有数字，只有文字。") == 0
        assert count_numbers("") == 0


class TestPunctuation:
    def test_chinese_and_english_punctuation(self):
        assert count_punctuation("你好，世界！Hello, world! (test)") == 6

    def test_unicode_punctuation_categories(self):
        text = "“引号”与《书名》——还有… 50% #标签 a+b=c"
        assert count_punctuation(text) == 9

    def test_empty(self):
        assert count_punctuation("") == 0


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", 0),
        ("只有一行", 1),
        ("第一行\n第二行\n", 2),
        ("第一行\r\n第二行\r\n第三行", 3),
        ("第一行\n\n第三行", 3),
        ("\n", 1),
    ],
)
def test_count_lines(text, expected):
    assert count_lines(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", 0),
        ("   \n\n\t", 0),
        ("只有一段\n第二行", 1),
        ("第一段\n\n第二段\n", 2),
        ("\n第一段\n第一段第二行\n\n\n第二段\n\n", 2),
        ("第一段\r\n\r\n第二段", 2),
    ],
)
def test_count_paragraphs(text, expected):
    assert count_paragraphs(text) == expected


class TestTopWords:
    def test_chinese_words(self):
        text = "文本统计工具可以统计文本。统计很重要。"
        assert count_top_words(text, top_n=2) == (("统计", 3), ("文本", 2))

    def test_english_words_are_case_insensitive_and_filter_stopwords(self):
        text = "Python is great. Python is fun. I love python!"
        assert count_top_words(text, top_n=2) == (("python", 3), ("fun", 1))
        assert count_top_words(text, top_n=2, use_stopwords=False) == (
            ("python", 3),
            ("is", 2),
        )

    def test_no_stopwords_keeps_function_words(self):
        text = "这是测试，这是测试。"
        with_stopwords = dict(count_top_words(text, top_n=10))
        without_stopwords = dict(count_top_words(text, top_n=10, use_stopwords=False))
        assert with_stopwords == {"测试": 2}
        assert without_stopwords["这是"] == 2
        assert without_stopwords["测试"] == 2

    def test_min_length_filters_short_words(self):
        text = "小猫喜欢小猫，小猫睡觉。"
        assert count_top_words(text, top_n=1, min_length=2) == (("小猫", 3),)
        assert count_top_words(text, top_n=3, min_length=3) == ()

    def test_numbers_and_punctuation_are_not_words(self):
        assert count_top_words("123 456 789，。！") == ()

    def test_top_n_zero_returns_empty(self):
        assert count_top_words("文本统计文本统计", top_n=0) == ()


def test_analyze_text():
    text = (
        "春眠不觉晓，处处闻啼鸟。\n"
        "夜来风雨声，花落知多少。\n"
        "\n"
        "Hello, world! 2026 年 3 月 14 日。\n"
    )
    stats = analyze_text(text, top_n=3)

    assert isinstance(stats, TextStats)
    assert stats.chinese_chars == 23
    assert stats.english_words == 2
    assert stats.numbers == 3
    assert stats.punctuation == 7
    assert stats.lines == 4
    assert stats.paragraphs == 2
    assert len(stats.top_words) == 3
    assert all(count >= 1 for _, count in stats.top_words)


def test_analyze_empty_text():
    assert analyze_text("") == TextStats(
        chinese_chars=0,
        english_words=0,
        numbers=0,
        punctuation=0,
        lines=0,
        paragraphs=0,
        top_words=(),
    )
