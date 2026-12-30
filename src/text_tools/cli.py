"""命令行入口。"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from .core import TextStats, analyze_text

DEFAULT_TOP_N = 5


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("必须是正整数") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("必须是正整数")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="text-tools",
        description="统计中文文本的汉字、英文单词、数字、标点、行数、段落数，并找出高频词。",
    )
    parser.add_argument(
        "file",
        nargs="?",
        default="-",
        help="要统计的文本文件路径；省略或写 - 时从标准输入读取",
    )
    parser.add_argument(
        "-n",
        "--top",
        type=_positive_int,
        default=DEFAULT_TOP_N,
        metavar="N",
        help=f"显示前 N 个高频词（默认 {DEFAULT_TOP_N}）",
    )
    parser.add_argument(
        "--min-length",
        type=_positive_int,
        default=1,
        metavar="N",
        help="高频词的最小长度（默认 1）",
    )
    parser.add_argument(
        "--no-stopwords",
        action="store_true",
        help="统计高频词时不过滤常见停用词",
    )
    parser.add_argument(
        "--encoding",
        default="utf-8-sig",
        help="文件编码（默认 utf-8-sig，可自动处理 UTF-8 BOM）",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="以 JSON 格式输出",
    )
    return parser


def _read_input(file: str, encoding: str) -> str:
    if file == "-":
        return sys.stdin.read()
    with open(file, "r", encoding=encoding) as handle:
        return handle.read()


def _stats_to_dict(stats: TextStats) -> dict[str, object]:
    return {
        "chinese_chars": stats.chinese_chars,
        "english_words": stats.english_words,
        "numbers": stats.numbers,
        "punctuation": stats.punctuation,
        "lines": stats.lines,
        "paragraphs": stats.paragraphs,
        "top_words": [
            {"word": word, "count": count} for word, count in stats.top_words
        ],
    }


def format_stats(stats: TextStats) -> str:
    """把统计结果格式化为适合终端阅读的中文文本。"""
    lines = [
        "文本统计",
        f"  汉字数：{stats.chinese_chars}",
        f"  英文单词数：{stats.english_words}",
        f"  数字个数：{stats.numbers}",
        f"  标点符号数：{stats.punctuation}",
        f"  行数：{stats.lines}",
        f"  段落数：{stats.paragraphs}",
        "",
        "高频词：",
    ]
    if stats.top_words:
        lines.extend(
            f"  {index}. {word}：{count} 次"
            for index, (word, count) in enumerate(stats.top_words, start=1)
        )
    else:
        lines.append("  暂无")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        text = _read_input(args.file, args.encoding)
    except FileNotFoundError:
        print(f"错误：找不到文件：{args.file}", file=sys.stderr)
        return 1
    except IsADirectoryError:
        print(f"错误：路径是目录，不是文件：{args.file}", file=sys.stderr)
        return 1
    except LookupError:
        print(f"错误：未知编码：{args.encoding}", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(
            f"错误：无法用编码 {args.encoding} 解码文件 {args.file}，可尝试 --encoding gbk",
            file=sys.stderr,
        )
        return 1
    except OSError as exc:
        reason = exc.strerror or str(exc)
        print(f"错误：无法读取文件 {args.file}：{reason}", file=sys.stderr)
        return 1

    stats = analyze_text(
        text,
        top_n=args.top,
        use_stopwords=not args.no_stopwords,
        min_length=args.min_length,
    )

    if args.as_json:
        print(json.dumps(_stats_to_dict(stats), ensure_ascii=False, indent=2))
    else:
        print(format_stats(stats))
    return 0
