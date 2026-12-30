from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from text_tools.cli import main

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"

SAMPLE_TEXT = "文本统计工具可以统计文本。\n\nHello, world! 2026 年。\n"


def run_module(
    *args: str,
    input_text: str | None = None,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = os.pathsep.join(
        part for part in (str(SRC_DIR), env.get("PYTHONPATH", "")) if part
    )
    kwargs: dict[str, object] = {}
    if input_text is None:
        kwargs["stdin"] = subprocess.DEVNULL
    else:
        kwargs["input"] = input_text
    return subprocess.run(
        [sys.executable, "-m", "text_tools", *args],
        text=True,
        encoding="utf-8",
        capture_output=True,
        cwd=cwd or ROOT,
        env=env,
        check=False,
        **kwargs,
    )


def test_module_entrypoint_file_and_stdin(tmp_path):
    sample = tmp_path / "sample.txt"
    sample.write_text(SAMPLE_TEXT, encoding="utf-8")

    file_result = run_module("--json", "-n", "2", str(sample))
    assert file_result.returncode == 0
    assert file_result.stderr == ""
    assert json.loads(file_result.stdout) == {
        "chinese_chars": 13,
        "english_words": 2,
        "numbers": 1,
        "punctuation": 4,
        "lines": 3,
        "paragraphs": 2,
        "top_words": [
            {"word": "文本", "count": 2},
            {"word": "统计", "count": 2},
        ],
    }

    stdin_result = run_module("-", input_text="你好，世界！\n")
    assert stdin_result.returncode == 0
    assert stdin_result.stderr == ""
    assert "汉字数：4" in stdin_result.stdout
    assert "标点符号数：2" in stdin_result.stdout


def test_reads_file_and_prints_report(tmp_path, capsys):
    sample = tmp_path / "sample.txt"
    sample.write_text(SAMPLE_TEXT, encoding="utf-8")

    exit_code = main([str(sample)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert "文本统计" in captured.out
    assert "汉字数：13" in captured.out
    assert "英文单词数：2" in captured.out
    assert "数字个数：1" in captured.out
    assert "标点符号数：4" in captured.out
    assert "行数：3" in captured.out
    assert "段落数：2" in captured.out
    assert "1. 文本：2 次" in captured.out
    assert "2. 统计：2 次" in captured.out


def test_reads_stdin_when_file_is_omitted(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("你好，世界！\nHello 2026.\n"))

    exit_code = main([])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert "汉字数：4" in captured.out
    assert "英文单词数：1" in captured.out
    assert "数字个数：1" in captured.out
    assert "标点符号数：3" in captured.out
    assert "行数：2" in captured.out
    assert "段落数：1" in captured.out


def test_explicit_dash_reads_stdin(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("你好，世界！\n"))

    exit_code = main(["-"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "汉字数：4" in captured.out
    assert "标点符号数：2" in captured.out


def test_json_output(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(SAMPLE_TEXT))

    exit_code = main(["--json", "-n", "2", "-"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert json.loads(captured.out) == {
        "chinese_chars": 13,
        "english_words": 2,
        "numbers": 1,
        "punctuation": 4,
        "lines": 3,
        "paragraphs": 2,
        "top_words": [
            {"word": "文本", "count": 2},
            {"word": "统计", "count": 2},
        ],
    }


def test_top_words_options(monkeypatch, capsys):
    text = "Python is great. Python is fun. I love python!"

    monkeypatch.setattr(sys, "stdin", io.StringIO(text))
    assert main(["--json", "-n", "2"]) == 0
    assert json.loads(capsys.readouterr().out)["top_words"] == [
        {"word": "python", "count": 3},
        {"word": "fun", "count": 1},
    ]

    monkeypatch.setattr(sys, "stdin", io.StringIO(text))
    assert main(["--json", "-n", "2", "--no-stopwords"]) == 0
    assert json.loads(capsys.readouterr().out)["top_words"] == [
        {"word": "python", "count": 3},
        {"word": "is", "count": 2},
    ]

    monkeypatch.setattr(sys, "stdin", io.StringIO("小猫喜欢小猫，小猫睡觉。"))
    assert main(["--json", "--min-length", "3"]) == 0
    assert json.loads(capsys.readouterr().out)["top_words"] == []


def test_empty_input(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))

    exit_code = main([])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "汉字数：0" in captured.out
    assert "英文单词数：0" in captured.out
    assert "数字个数：0" in captured.out
    assert "标点符号数：0" in captured.out
    assert "行数：0" in captured.out
    assert "段落数：0" in captured.out
    assert "高频词：\n  暂无" in captured.out


def test_utf8_bom_is_handled(tmp_path, capsys):
    sample = tmp_path / "bom.txt"
    sample.write_bytes("你好，世界！\n".encode("utf-8-sig"))

    exit_code = main(["--json", str(sample)])
    captured = capsys.readouterr()

    assert exit_code == 0
    payload = json.loads(captured.out)
    assert payload["chinese_chars"] == 4
    assert payload["top_words"] == [
        {"word": "世界", "count": 1},
        {"word": "你好", "count": 1},
    ]


def test_gbk_encoding_option(tmp_path, capsys):
    sample = tmp_path / "gbk.txt"
    sample.write_bytes("中文测试 123。\n".encode("gbk"))

    assert main([str(sample)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "无法用编码 utf-8-sig 解码文件" in captured.err

    assert main(["--encoding", "gbk", "--json", str(sample)]) == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["chinese_chars"] == 4
    assert payload["numbers"] == 1
    assert payload["punctuation"] == 1


def test_missing_file(tmp_path, capsys):
    exit_code = main(["no-such-file.txt"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert "找不到文件" in captured.err


def test_directory_path(tmp_path, capsys):
    exit_code = main([str(tmp_path)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert "不是文件" in captured.err


def test_unknown_encoding(tmp_path, capsys):
    sample = tmp_path / "sample.txt"
    sample.write_text("测试", encoding="utf-8")

    exit_code = main(["--encoding", "no-such-encoding", str(sample)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "未知编码" in captured.err


@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_invalid_top_value(value, capsys):
    with pytest.raises(SystemExit) as exc_info:
        main(["--top", value])

    assert exc_info.value.code == 2
    assert "必须是正整数" in capsys.readouterr().err


def test_help(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])

    captured = capsys.readouterr()
    assert exc_info.value.code == 0
    assert "usage: text-tools" in captured.out
    assert "--json" in captured.out
