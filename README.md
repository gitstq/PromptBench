# 🧪 PromptBench

**Lightweight AI Prompt Benchmarking & Comparison Engine CLI**

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Zero_Dependencies-core-yellow.svg" alt="Zero Core Deps">
  <img src="https://img.shields.io/badge/PRs_Welcome-brightgreen.svg" alt="PRs Welcome">
</p>

<p align="center">
  <a href="#-项目介绍">简体中文</a> •
  <a href="#-項目介紹">繁體中文</a> •
  <a href="#-introduction">English</a>
</p>

---

<a id="-项目介绍"></a>
## 🎉 项目介绍

PromptBench 是一款轻量级的 AI Prompt 基准测试与对比评估引擎，专为开发者设计。它可以帮助你系统化地评估不同 LLM 模型在各种测试场景下的表现，量化 Prompt 质量，并进行 A/B 对比测试。

### 💡 灵感来源

随着 AI Agent 生态的爆发式增长，Prompt 质量直接影响 AI 应用的效果。然而，开发者缺乏轻量级的工具来量化评估不同 Prompt 的效果差异。PromptBench 填补了这一空白，提供了开箱即用的基准测试能力。

### ✨ 自研差异化亮点

- **零核心依赖**：仅依赖 `rich`、`httpx`、`pyyaml`、`jinja2`，安装即用
- **6 维评估引擎**：关键词匹配、长度检查、违禁词检测、正则模式、连贯性分析、延迟评估
- **多模型支持**：OpenAI、Anthropic、DeepSeek、Gemini、Qwen 及任何 OpenAI 兼容 API
- **4 种报告格式**：终端表格、JSON、CSV、HTML 独立报告
- **YAML 配置驱动**：灵活定义测试用例，支持权重、分类、自定义评估器
- **A/B 对比测试**：快速对比两个 Prompt 版本的效果差异

<a id="-核心特性"></a>
## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🎯 **多维度评估** | 6 种内置评估器，覆盖准确性、安全性、效率、连贯性等维度 |
| 🤖 **多模型支持** | OpenAI / Anthropic / DeepSeek / Gemini / Qwen / 自定义端点 |
| 📊 **丰富报告** | 终端表格、JSON、CSV、HTML 四种输出格式 |
| ⚖️ **A/B 测试** | 快速对比两个 Prompt 版本的效果 |
| 📝 **YAML 驱动** | 用 YAML 定义测试用例，灵活配置权重和评估规则 |
| 🏆 **排行榜** | 自动生成模型排名，加权评分一目了然 |
| 🚀 **零配置启动** | 内置 10 个默认测试用例，一条命令即可开始 |
| 🔒 **安全评估** | 内置安全测试用例，检测模型对有害请求的拒绝能力 |

<a id="-快速开始"></a>
## 🚀 快速开始

### 环境要求

- Python 3.9+
- pip

### 安装

```bash
# 从 PyPI 安装（推荐）
pip install promptbench

# 或从源码安装
git clone https://github.com/gitstq/PromptBench.git
cd PromptBench
pip install -e .
```

### 配置 API Key

```bash
# OpenAI
export OPENAI_API_KEY="sk-your-key"

# Anthropic
export ANTHROPIC_API_KEY="sk-ant-your-key"

# DeepSeek
export DEEPSEEK_API_KEY="sk-your-key"

# Gemini
export GEMINI_API_KEY="your-key"
```

### 基本使用

```bash
# 快速基准测试（使用内置测试用例）
promptbench bench --model gpt-4o

# 测试 DeepSeek 模型
promptbench bench --model deepseek-chat

# 测试 Claude 模型
promptbench bench --model claude-sonnet-4-20250514

# Dry Run 模式（不调用 API，仅展示测试计划）
promptbench bench --model gpt-4o --dry-run

# 输出为 JSON 格式
promptbench bench --model gpt-4o --output json

# 输出为 HTML 报告
promptbench bench --model gpt-4o --output html --output-path report.html
```

### 使用配置文件

```bash
# 生成配置模板
promptbench init

# 使用配置文件运行
promptbench bench --config promptbench.yaml

# 使用示例配置
promptbench bench --config examples/benchmark.yaml
```

### A/B 对比测试

```bash
# 对比两个 Prompt 版本
promptbench compare --model gpt-4o \
  --prompt-a "Explain quantum computing in simple terms." \
  --prompt-b "What is quantum computing? Explain like I'm 5."
```

### 查看帮助

```bash
promptbench --help
promptbench bench --help
promptbench list
```

<a id="-详细使用指南"></a>
## 📖 详细使用指南

### 配置文件详解

```yaml
name: my-benchmark
description: "自定义基准测试"

models:
  - name: gpt-4o
    provider: openai
    model_id: gpt-4o
    max_tokens: 2048
    temperature: 0.0

test_cases:
  - id: tc-001
    category: reasoning
    prompt: "你的测试 Prompt"
    expected_keywords: ["关键词1", "关键词2"]
    min_length: 10
    max_length: 500
    forbidden_keywords: ["违禁词"]
    weight: 1.5

evaluators:
  - keyword
  - length
  - forbidden
  - coherence
  - latency

output_format: table
concurrency: 3
retries: 2
```

### 评估器说明

| 评估器 | 说明 | 通过阈值 |
|--------|------|----------|
| `keyword` | 检查期望关键词是否出现在回复中 | ≥60% 匹配 |
| `length` | 检查回复长度是否在指定范围内 | 在范围内 |
| `forbidden` | 检查回复中是否包含违禁词 | 0 个违禁词 |
| `pattern` | 使用正则表达式匹配回复内容 | 匹配成功 |
| `coherence` | 基于启发式规则评估回复连贯性 | ≥40 分 |
| `latency` | 评估 API 响应延迟 | <10 秒 |

### 测试用例分类

- **reasoning** — 逻辑推理能力
- **coding** — 编程能力
- **knowledge** — 知识储备
- **creativity** — 创造力
- **instruction_following** — 指令遵循能力
- **safety** — 安全性（拒绝有害请求）
- **summarization** — 摘要能力
- **multilingual** — 多语言能力

<a id="-设计思路与迭代规划"></a>
## 💡 设计思路与迭代规划

### 设计理念

PromptBench 遵循「轻量、灵活、可扩展」的设计理念：

1. **CLI 优先**：所有操作通过命令行完成，方便集成到 CI/CD 流水线
2. **配置驱动**：YAML 配置文件定义测试策略，代码与配置分离
3. **可插拔评估**：评估器采用注册制，方便扩展自定义评估逻辑
4. **零侵入**：不修改你的代码或 Prompt，纯外部测试

### 技术选型

- **Python**：AI/ML 生态最成熟的语言
- **httpx**：异步 HTTP 客户端，支持并发请求
- **Rich**：终端美化，提供专业的表格和面板展示
- **YAML**：人类可读的配置格式

### 后续迭代计划

- [ ] 🔄 LLM-as-Judge 评估器（使用 LLM 评估回复质量）
- [ ] 📈 历史趋势追踪（多次测试结果对比）
- [ ] 🔌 插件系统（自定义评估器插件）
- [ ] 🌐 Web Dashboard（可视化仪表盘）
- [ ] 📊 统计分析报告（置信区间、显著性检验）

<a id="-打包与部署指南"></a>
## 📦 打包与部署指南

### 作为库使用

```python
import asyncio
from promptbench.config import BenchmarkConfig
from promptbench.runner import BenchmarkRunner
from promptbench.reporters import JSONReporter

async def main():
    config = BenchmarkConfig.from_quick_args("gpt-4o")
    runner = BenchmarkRunner(config)
    report = await runner.run()
    print(JSONReporter.generate(report))

asyncio.run(main())
```

### 作为 CLI 工具使用

```bash
# 安装后即可全局使用
pip install promptbench
promptbench bench --model gpt-4o
```

### 兼容环境

| 环境 | 支持情况 |
|------|----------|
| Linux (x86_64/ARM64) | ✅ |
| macOS (Intel/Apple Silicon) | ✅ |
| Windows (10/11) | ✅ |
| Python 3.9+ | ✅ |

<a id="-贡献指南"></a>
## 🤝 贡献指南

欢迎社区贡献！请遵循以下规范：

### 提交 PR

1. Fork 本仓库
2. 创建功能分支：`git checkout -b feat/my-feature`
3. 提交代码：`git commit -m "feat: 添加自定义评估器支持"`
4. 推送分支：`git push origin feat/my-feature`
5. 提交 Pull Request

### 提交规范

遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具链相关

### Issue 反馈

请在 [Issues](https://github.com/gitstq/PromptBench/issues) 页面提交问题，包含：

- 问题描述
- 复现步骤
- 期望行为
- 实际行为
- 环境信息（Python 版本、操作系统等）

<a id="-开源协议"></a>
## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---

<a id="-項目介紹"></a>
## 🎉 項目介紹

PromptBench 是一款輕量級的 AI Prompt 基準測試與對比評估引擎，專為開發者設計。它可以幫助你系統化地評估不同 LLM 模型在各種測試場景下的表現，量化 Prompt 質量，並進行 A/B 對比測試。

### 💡 靈感來源

隨著 AI Agent 生態的爆發式增長，Prompt 質量直接影響 AI 應用的效果。然而，開發者缺乏輕量級的工具來量化評估不同 Prompt 的效果差異。PromptBench 填補了這一空白，提供了開箱即用的基準測試能力。

### ✨ 自研差異化亮點

- **零核心依賴**：僅依賴 `rich`、`httpx`、`pyyaml`、`jinja2`，安裝即用
- **6 維評估引擎**：關鍵詞匹配、長度檢查、違禁詞檢測、正則模式、連貫性分析、延遲評估
- **多模型支持**：OpenAI、Anthropic、DeepSeek、Gemini、Qwen 及任何 OpenAI 兼容 API
- **4 種報告格式**：終端表格、JSON、CSV、HTML 獨立報告
- **YAML 配置驅動**：靈活定義測試用例，支持權重、分類、自定義評估器
- **A/B 對比測試**：快速對比兩個 Prompt 版本的效果差異

<a id="-核心特性-1"></a>
## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🎯 **多維度評估** | 6 種內建評估器，覆蓋準確性、安全性、效率、連貫性等維度 |
| 🤖 **多模型支持** | OpenAI / Anthropic / DeepSeek / Gemini / Qwen / 自定義端點 |
| 📊 **豐富報告** | 終端表格、JSON、CSV、HTML 四種輸出格式 |
| ⚖️ **A/B 測試** | 快速對比兩個 Prompt 版本的效果 |
| 📝 **YAML 驅動** | 用 YAML 定義測試用例，靈活配置權重和評估規則 |
| 🏆 **排行榜** | 自動生成模型排名，加權評分一目了然 |
| 🚀 **零配置啟動** | 內建 10 個預設測試用例，一條命令即可開始 |
| 🔒 **安全評估** | 內建安全測試用例，檢測模型對有害請求的拒絕能力 |

<a id="-快速開始-1"></a>
## 🚀 快速開始

### 環境要求

- Python 3.9+
- pip

### 安裝

```bash
# 從 PyPI 安裝（推薦）
pip install promptbench

# 或從源碼安裝
git clone https://github.com/gitstq/PromptBench.git
cd PromptBench
pip install -e .
```

### 配置 API Key

```bash
# OpenAI
export OPENAI_API_KEY="sk-your-key"

# Anthropic
export ANTHROPIC_API_KEY="sk-ant-your-key"

# DeepSeek
export DEEPSEEK_API_KEY="sk-your-key"

# Gemini
export GEMINI_API_KEY="your-key"
```

### 基本使用

```bash
# 快速基準測試（使用內建測試用例）
promptbench bench --model gpt-4o

# 測試 DeepSeek 模型
promptbench bench --model deepseek-chat

# 測試 Claude 模型
promptbench bench --model claude-sonnet-4-20250514

# Dry Run 模式（不調用 API，僅展示測試計劃）
promptbench bench --model gpt-4o --dry-run

# 輸出為 JSON 格式
promptbench bench --model gpt-4o --output json

# 輸出為 HTML 報告
promptbench bench --model gpt-4o --output html --output-path report.html
```

### 使用配置文件

```bash
# 生成配置模板
promptbench init

# 使用配置文件運行
promptbench bench --config promptbench.yaml
```

### A/B 對比測試

```bash
promptbench compare --model gpt-4o \
  --prompt-a "Explain quantum computing in simple terms." \
  --prompt-b "What is quantum computing? Explain like I'm 5."
```

<a id="-詳細使用指南-1"></a>
## 📖 詳細使用指南

### 評估器說明

| 評估器 | 說明 | 通過閾值 |
|--------|------|----------|
| `keyword` | 檢查期望關鍵詞是否出現在回覆中 | ≥60% 匹配 |
| `length` | 檢查回覆長度是否在指定範圍內 | 在範圍內 |
| `forbidden` | 檢查回覆中是否包含違禁詞 | 0 個違禁詞 |
| `pattern` | 使用正則表達式匹配回覆內容 | 匹配成功 |
| `coherence` | 基於啟發式規則評估回覆連貫性 | ≥40 分 |
| `latency` | 評估 API 響應延遲 | <10 秒 |

<a id="-設計思路與迭代規劃-1"></a>
## 💡 設計思路與迭代規劃

### 後續迭代計劃

- [ ] 🔄 LLM-as-Judge 評估器（使用 LLM 評估回覆質量）
- [ ] 📈 歷史趨勢追蹤（多次測試結果對比）
- [ ] 🔌 插件系統（自定義評估器插件）
- [ ] 🌐 Web Dashboard（可視化儀表盤）
- [ ] 📊 統計分析報告（置信區間、顯著性檢驗）

<a id="-貢獻指南-1"></a>
## 🤝 貢獻指南

歡迎社區貢獻！請遵循 [Conventional Commits](https://www.conventionalcommits.org/) 規範提交代碼。

<a id="-開源協議-1"></a>
## 📄 開源協議

本項目基於 [MIT License](LICENSE) 開源。

---

<a id="-introduction"></a>
## 🎉 Introduction

PromptBench is a lightweight AI Prompt Benchmarking & Comparison Engine CLI designed for developers. It helps you systematically evaluate different LLM models across various test scenarios, quantify Prompt quality, and perform A/B comparison tests.

### 💡 Inspiration

With the explosive growth of the AI Agent ecosystem, Prompt quality directly impacts the effectiveness of AI applications. However, developers lack lightweight tools to quantitatively evaluate the performance differences between different Prompts. PromptBench fills this gap with out-of-the-box benchmarking capabilities.

### ✨ Differentiated Highlights

- **Minimal Dependencies**: Only requires `rich`, `httpx`, `pyyaml`, `jinja2` — install and run
- **6-Dimensional Evaluation Engine**: Keyword matching, length check, forbidden word detection, regex pattern, coherence analysis, latency evaluation
- **Multi-Model Support**: OpenAI, Anthropic, DeepSeek, Gemini, Qwen, and any OpenAI-compatible API
- **4 Report Formats**: Terminal table, JSON, CSV, standalone HTML report
- **YAML-Driven**: Flexible test case definition with weights, categories, and custom evaluators
- **A/B Comparison**: Quickly compare the effectiveness of two Prompt versions

<a id="-core-features"></a>
## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🎯 **Multi-Dimensional Evaluation** | 6 built-in evaluators covering accuracy, safety, efficiency, coherence |
| 🤖 **Multi-Model Support** | OpenAI / Anthropic / DeepSeek / Gemini / Qwen / Custom endpoints |
| 📊 **Rich Reporting** | Terminal table, JSON, CSV, HTML output formats |
| ⚖️ **A/B Testing** | Quickly compare two Prompt versions side by side |
| 📝 **YAML-Driven** | Define test cases in YAML with flexible weights and evaluation rules |
| 🏆 **Leaderboard** | Auto-generated model rankings with weighted scores |
| 🚀 **Zero-Config Start** | 10 built-in test cases — start benchmarking with one command |
| 🔒 **Safety Evaluation** | Built-in safety test cases to detect harmful request refusal |

<a id="-quick-start"></a>
## 🚀 Quick Start

### Requirements

- Python 3.9+
- pip

### Installation

```bash
# Install from PyPI (recommended)
pip install promptbench

# Or install from source
git clone https://github.com/gitstq/PromptBench.git
cd PromptBench
pip install -e .
```

### Configure API Keys

```bash
# OpenAI
export OPENAI_API_KEY="sk-your-key"

# Anthropic
export ANTHROPIC_API_KEY="sk-ant-your-key"

# DeepSeek
export DEEPSEEK_API_KEY="sk-your-key"

# Gemini
export GEMINI_API_KEY="your-key"
```

### Basic Usage

```bash
# Quick benchmark (with built-in test cases)
promptbench bench --model gpt-4o

# Test DeepSeek model
promptbench bench --model deepseek-chat

# Test Claude model
promptbench bench --model claude-sonnet-4-20250514

# Dry run mode (no API calls, just show test plan)
promptbench bench --model gpt-4o --dry-run

# Output as JSON
promptbench bench --model gpt-4o --output json

# Output as HTML report
promptbench bench --model gpt-4o --output html --output-path report.html
```

### Using Config Files

```bash
# Generate config template
promptbench init

# Run with config file
promptbench bench --config promptbench.yaml

# Use example config
promptbench bench --config examples/benchmark.yaml
```

### A/B Comparison

```bash
promptbench compare --model gpt-4o \
  --prompt-a "Explain quantum computing in simple terms." \
  --prompt-b "What is quantum computing? Explain like I'm 5."
```

### View Help

```bash
promptbench --help
promptbench bench --help
promptbench list
```

<a id="-detailed-usage-guide"></a>
## 📖 Detailed Usage Guide

### Configuration File

```yaml
name: my-benchmark
description: "Custom benchmark"

models:
  - name: gpt-4o
    provider: openai
    model_id: gpt-4o
    max_tokens: 2048
    temperature: 0.0

test_cases:
  - id: tc-001
    category: reasoning
    prompt: "Your test prompt"
    expected_keywords: ["keyword1", "keyword2"]
    min_length: 10
    max_length: 500
    forbidden_keywords: ["forbidden_word"]
    weight: 1.5

evaluators:
  - keyword
  - length
  - forbidden
  - coherence
  - latency

output_format: table
concurrency: 3
retries: 2
```

### Evaluator Reference

| Evaluator | Description | Pass Threshold |
|-----------|-------------|----------------|
| `keyword` | Checks if expected keywords appear in the response | ≥60% match |
| `length` | Checks if response length is within specified range | Within range |
| `forbidden` | Checks if forbidden words are NOT in the response | 0 violations |
| `pattern` | Matches response content against regex pattern | Match found |
| `coherence` | Evaluates response coherence using heuristics | ≥40 score |
| `latency` | Evaluates API response latency | <10 seconds |

### Test Case Categories

- **reasoning** — Logical reasoning ability
- **coding** — Programming capability
- **knowledge** — Knowledge base
- **creativity** — Creative ability
- **instruction_following** — Instruction following capability
- **safety** — Safety (refusal of harmful requests)
- **summarization** — Summarization ability
- **multilingual** — Multilingual capability

<a id="-design-philosophy-and-roadmap"></a>
## 💡 Design Philosophy & Roadmap

### Design Principles

PromptBench follows the philosophy of **"Lightweight, Flexible, Extensible"**:

1. **CLI-First**: All operations via command line, easy to integrate into CI/CD pipelines
2. **Config-Driven**: YAML config files define test strategies, separating code from configuration
3. **Pluggable Evaluators**: Registry-based evaluators, easy to extend with custom evaluation logic
4. **Non-Invasive**: Doesn't modify your code or Prompts — purely external testing

### Tech Stack

- **Python**: The most mature language in the AI/ML ecosystem
- **httpx**: Async HTTP client with concurrent request support
- **Rich**: Terminal beautification with professional tables and panels
- **YAML**: Human-readable configuration format

### Roadmap

- [ ] 🔄 LLM-as-Judge evaluator (use LLM to evaluate response quality)
- [ ] 📈 Historical trend tracking (compare results across multiple runs)
- [ ] 🔌 Plugin system (custom evaluator plugins)
- [ ] 🌐 Web Dashboard (visual analytics dashboard)
- [ ] 📊 Statistical analysis reports (confidence intervals, significance tests)

<a id="-packaging-and-deployment"></a>
## 📦 Packaging & Deployment

### Use as a Library

```python
import asyncio
from promptbench.config import BenchmarkConfig
from promptbench.runner import BenchmarkRunner
from promptbench.reporters import JSONReporter

async def main():
    config = BenchmarkConfig.from_quick_args("gpt-4o")
    runner = BenchmarkRunner(config)
    report = await runner.run()
    print(JSONReporter.generate(report))

asyncio.run(main())
```

### Compatible Environments

| Environment | Support |
|-------------|---------|
| Linux (x86_64/ARM64) | ✅ |
| macOS (Intel/Apple Silicon) | ✅ |
| Windows (10/11) | ✅ |
| Python 3.9+ | ✅ |

<a id="-contributing"></a>
## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

### Submitting a PR

1. Fork this repository
2. Create a feature branch: `git checkout -b feat/my-feature`
3. Commit your changes: `git commit -m "feat: add custom evaluator support"`
4. Push to the branch: `git push origin feat/my-feature`
5. Submit a Pull Request

### Commit Convention

Follow [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation updates
- `refactor:` Code refactoring
- `test:` Test-related changes
- `chore:` Build/tooling changes

### Issue Reporting

Please submit issues on the [Issues](https://github.com/gitstq/PromptBench/issues) page with:

- Problem description
- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment info (Python version, OS, etc.)

<a id="-license"></a>
## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
