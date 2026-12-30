# text-tools

一个轻量的中文文本统计命令行小工具：统计汉字数、英文单词数、数字个数、标点符号数、行数、段落数，并找出出现次数最多的词。支持直接读取文件，也支持从标准输入读取，适合统计文章、周报、读书笔记和 Markdown 草稿等文本。

## 功能

- 六项基础统计：汉字数、英文单词数、数字个数、标点符号数、行数、段落数。
- 高频词：中文使用 jieba 分词，英文按单词切分，默认过滤常见中英文停用词。
- 两种输入方式：命令行直接传文件路径，或从标准输入（管道、重定向）读取。
- 灵活输出：默认中文报表，`--json` 输出机器可读的 JSON。
- 文件编码可调：默认 `utf-8-sig`，可用 `--encoding gbk` 读取 GBK 文件。
- 安装后完全离线运行，不依赖网络。

## 统计口径

| 指标 | 口径 |
| --- | --- |
| 汉字数 | 统计 Unicode 汉字区块中的字符（含常用汉字、扩展区汉字和兼容表意文字），一个汉字算 1。 |
| 英文单词数 | 连续英文字母算 1 个单词；词内撇号不拆分，如 `don't`、`it's` 各算 1 个；连字符拆开，如 `well-known` 算 2 个。 |
| 数字个数 | 连续数字算 1 个，支持小数和千分位逗号：`2026`、`3.14`、`1,000` 各算 1 个。 |
| 标点符号数 | 按 Unicode 标点类别（`P*`）逐字符统计，中英文标点都计入，如 `，。！？、；：“”《》` 和 `, . ! ? ( )`；`+`、`=`、`$` 等符号不计入。 |
| 行数 | 按换行拆分；末尾换行不额外算一行，空行计入行数；空文本为 0 行。 |
| 段落数 | 以一个或多个空行分隔段落，连续非空行算同一段；首尾空行忽略；空文本为 0 段。 |
| 高频词 | 中文用 jieba 精确模式分词，英文按单词切分并转为小写；默认过滤常见中英文停用词；按出现次数降序排列，次数相同时按词的 Unicode 顺序排列；默认显示前 5 个，可用 `-n` 调整。 |

高频词依赖 jieba 的中文分词结果，专有名词、网络新词或繁体中文的分词效果可能与预期略有差异。可以用 `--min-length` 过滤过短的词，或用 `--no-stopwords` 保留“的、了、是、the、is”等常见停用词。默认停用词表见 [`src/text_tools/stopwords.py`](src/text_tools/stopwords.py)。

## 安装

需要 Python 3.10 或更高版本。

```bash
git clone https://github.com/2109588316/text-tools.git
cd text-tools

python3 -m venv .venv
source .venv/bin/activate  # Windows 使用 .venv\Scripts\activate

python -m pip install -e .
```

安装完成后，终端里就可以直接使用 `text-tools` 命令；也可以用 `python -m text_tools` 达到同样效果。如果只想安装而不改动源码，把 `python -m pip install -e .` 换成 `python -m pip install .` 即可。

## 使用方法

```bash
text-tools 文件.txt            # 读取文件
cat 文件.txt | text-tools      # 从标准输入读取
text-tools - < 文件.txt        # 显式使用 - 从标准输入读取
text-tools 文件.txt -n 10      # 显示前 10 个高频词
text-tools 文件.txt --json     # 输出 JSON
```

### 命令行选项

| 选项 | 说明 |
| --- | --- |
| `FILE` | 要统计的文本文件路径；省略或写 `-` 时从标准输入读取。 |
| `-n N`, `--top N` | 显示前 N 个高频词，默认 `5`，必须为正整数。 |
| `--min-length N` | 高频词的最小长度，默认 `1`，必须为正整数。 |
| `--no-stopwords` | 统计高频词时不过滤常见中英文停用词。 |
| `--encoding ENCODING` | 读取文件时使用的编码，默认 `utf-8-sig`（可自动去掉 UTF-8 BOM）；读取 GBK 文件可用 `--encoding gbk`。 |
| `--json` | 以 JSON 格式输出，字段包括 `chinese_chars`、`english_words`、`numbers`、`punctuation`、`lines`、`paragraphs` 和 `top_words`。 |
| `-h`, `--help` | 显示帮助信息。 |

## 真实例子

仓库里的 [`examples/`](examples/) 目录附带了两段示例文本，下面的输出都是实际运行结果。

### 例子 1：直接统计文件

统计一篇三段的读书随笔 [`examples/prose.txt`](examples/prose.txt)：

```bash
text-tools examples/prose.txt
```

输出：

```text
文本统计
  汉字数：185
  英文单词数：0
  数字个数：0
  标点符号数：21
  行数：5
  段落数：3

高频词：
  1. 一杯：2 次
  2. 一盏：2 次
  3. 剩下：2 次
  4. 故事：2 次
  5. 读：2 次
```

三段文字之间有 2 个空行，所以是 5 行、3 段。高频词都出现了 2 次，按 Unicode 顺序排列。

### 例子 2：从标准输入读取中英混排文本

通过管道读取 [`examples/mixed.txt`](examples/mixed.txt)，并只看前 3 个高频词：

```bash
cat examples/mixed.txt | text-tools -n 3
```

输出：

```text
文本统计
  汉字数：151
  英文单词数：5
  数字个数：5
  标点符号数：21
  行数：5
  段落数：3

高频词：
  1. 统计：3 次
  2. 处理：2 次
  3. 工具：2 次
```

这段文本里的 `text-tools` 按连字符拆成 `text` 和 `tools` 两个英文单词，`1,250` 和 `0.8` 各算一个数字，所以英文单词数为 5（`text`、`tools`、`Python`、`English`、`Markdown`），数字个数为 5（`3`、`12`、`1,250`、`0.8`、`2026`）。需要接入其他脚本时，可以加上 `--json` 得到 JSON 格式的结果。

## 开发与测试

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
```

测试覆盖各项统计口径、边界情况（空文本、UTF-8 BOM、GBK 编码、无效参数、文件读取错误等）以及命令行输入输出。当前测试结果：`50 passed`。

## 项目结构

```text
text-tools/
├── examples/              # 示例文本
├── src/text_tools/
│   ├── __init__.py        # 包导出
│   ├── __main__.py        # python -m text_tools 入口
│   ├── cli.py             # 命令行参数、输入输出
│   ├── core.py            # 统计与高频词逻辑
│   └── stopwords.py       # 默认停用词表
├── tests/
│   ├── test_cli.py
│   └── test_core.py
├── pyproject.toml
└── README.md
```
