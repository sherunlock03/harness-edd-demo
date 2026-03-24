# Harness & EDD 实战演示项目

> 通过一个"智能代码审查助手"项目，深入理解 Harness 和 EDD 两个核心概念

## 📚 概念速览

### Harness（马具/驾驭环境）

**Harness 是让 AI 智能体能够可靠工作的整套工程环境。**

就像马具让马的力量变得可控、可用，Harness 让 AI 模型的能力变得可预测、可靠。

```
AI 模型（野马） + Harness（马具） = 可控的智能输出
```

**核心组件：**
- 🔧 **工具层**：智能体可以调用的工具（有输入输出约束）
- 📋 **格式层**：信息的结构化格式（防止上下文淹没）
- 🛡️ **护栏层**：错误拦截与恢复机制
- 🧠 **上下文管理层**：历史压缩、状态保持

### EDD（评估驱动开发）

**EDD = Evaluation-Driven Development，先写评估，再开发功能。**

```
传统开发：做功能 → 上线 → 出问题再改
EDD 开发：定义评估 → 开发功能 → 持续评估 → 迭代优化
```

**核心流程：**
1. 定义评估指标（准确率、召回率、延迟、成本...）
2. 构建评估数据集
3. 设计评估方法
4. 开发功能（在评估约束下）
5. 持续评估与迭代

---

## 🏗️ 项目结构

```
harness-edd-demo/
├── README.md                    # 本文档
│
├── harness/                     # Harness 实现
│   ├── __init__.py
│   ├── tools.py                 # 工具定义（带约束）
│   ├── context.py               # 上下文管理
│   ├── guardrails.py            # 护栏机制
│   └── format.py                # 输出格式化
│
├── edd/                         # EDD 实现
│   ├── __init__.py
│   ├── metrics.py               # 评估指标定义
│   ├── test_cases.py            # 测试数据集
│   └── evaluator.py             # 评估流程
│
├── agent/                       # 智能体实现
│   ├── __init__.py
│   └── code_reviewer.py         # 代码审查智能体
│
├── tests/                       # 测试
│   └── test_evaluator.py
│
├── examples/                    # 使用示例
│   ├── demo_harness.py          # Harness 演示
│   └── demo_edd.py              # EDD 演示
│
└── requirements.txt
```

---

## 🚀 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 运行 Harness 演示
python examples/demo_harness.py

# 运行 EDD 演示
python examples/demo_edd.py

# 运行评估
python -m pytest tests/
```

---

## 📖 详细说明

### 1. Harness 部分 (`harness/`)

展示了如何为 AI 智能体构建可靠的运行环境：

| 文件 | 作用 | Harness 概念对应 |
|------|------|------------------|
| `tools.py` | 定义智能体可调用的工具，带输入输出约束 | 工具层 |
| `format.py` | 结构化输出格式，防止上下文污染 | 格式层 |
| `guardrails.py` | 错误拦截、重试、降级机制 | 护栏层 |
| `context.py` | 历史压缩、状态管理 | 上下文管理 |

**关键设计：**
- 工具有明确的输入输出类型
- 搜索结果有上限，防止上下文淹没
- 错误自动拦截，不会级联传播

### 2. EDD 部分 (`edd/`)

展示了如何用评估驱动开发：

| 文件 | 作用 | EDD 流程对应 |
|------|------|--------------|
| `metrics.py` | 定义评估指标（准确率、完整性、实用性...） | 定义指标 |
| `test_cases.py` | 测试数据集，包含各种边界情况 | 构建数据集 |
| `evaluator.py` | 运行评估，生成报告 | 评估流程 |

**关键设计：**
- 评估指标明确、可量化
- 测试用例覆盖正常、边界、失败场景
- 评估结果指导迭代方向

---

## 🔄 Harness + EDD 协同

```
┌─────────────────────────────────────────────────────────────┐
│                        开发流程                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   EDD 流程（怎么开发）                                       │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐               │
│   │ 定义指标 │ -> │ 构建数据 │ -> │ 开发功能 │               │
│   └─────────┘    └─────────┘    └────┬────┘               │
│        ↑                              │                     │
│        │         ┌─────────┐          ↓                     │
│        └─────────│ 运行评估 │ <────────┘                     │
│                  └────┬────┘                                │
│                       │                                     │
│   Harness 环境（在哪里运行）                                 │
│   ┌───────────────────┴───────────────────┐                │
│   │  工具 │ 格式 │ 护栏 │ 上下文           │                │
│   └───────────────────────────────────────┘                │
│                                                             │
└─────────────────────────────────────────────────────────────┘

EDD = 开发方法论（先写评估再开发）
Harness = 运行环境设计（让智能体可靠执行）
```

---

## 📝 示例：代码审查智能体

### 没有 Harness 的问题

```python
# ❌ 没有约束的"裸"调用
result = llm.generate(f"Review this code: {code}")

# 问题：
# 1. 输出格式不可控（可能返回段落、列表、表格...）
# 2. 错误没有处理（API 超时怎么办？）
# 3. 上下文可能爆炸（代码太长怎么办？）
```

### 有 Harness 的设计

```python
# ✅ 有 Harness 约束
from harness import tools, format, guardrails

# 1. 工具有约束
review = tools.code_review(
    code=code,
    max_length=500,        # 防止输出过长
    format="structured"    # 强制结构化输出
)

# 2. 错误有护栏
with guardrails.timeout(30):
    with guardrails.retry(max_attempts=3):
        result = review.execute()

# 3. 输出有格式
formatted = format.CodeReviewResult.parse(result)
```

### 有 EDD 的评估

```python
from edd import evaluator, metrics

# 定义评估
evaluation = evaluator.CodeReviewEvaluator(
    metrics=[
        metrics.Accuracy(),        # 发现的 Bug 是否真实存在？
        metrics.Completeness(),    # 是否漏掉明显问题？
        metrics.Actionable(),      # 建议是否可操作？
    ]
)

# 运行评估
report = evaluation.run(test_cases)

# 评估报告告诉你：哪里做得好，哪里需要改进
print(report.summary())
# Output:
# ┌─────────────────────────────────────┐
# │ Code Review Evaluation Report       │
# ├─────────────────────────────────────┤
# │ Accuracy:     85% ████████░░        │
# │ Completeness: 70% ███████░░░        │
# │ Actionable:   90% █████████░        │
# │                                     │
# │ Recommendations:                    │
# │ - Improve detection of SQL injection│
# │ - Add more context for suggestions  │
# └─────────────────────────────────────┘
```

---

## 🎯 核心要点

1. **Harness 不是提示词** — 它是完整的工程环境设计
2. **EDD 不是测试** — 它是开发方法论，评估先于功能
3. **两者互补** — EDD 告诉你"什么是好"，Harness 让你能"可靠地做到好"

---

## 📚 延伸阅读

- [SWE-agent 论文](https://swe-agent.com/) - ACI（智能体-计算机接口）的起源
- [OpenAI Harness 工程](https://openai.com/index/harness-engineering/) - 零人工代码的百万行项目
- [Anthropic Claude Code](https://www.anthropic.com/claude-code) - 长程智能体的 Harness 设计