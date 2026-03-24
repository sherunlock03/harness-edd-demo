"""
EDD - 评估驱动开发

EDD = Evaluation-Driven Development
核心理念：先写评估，再开发功能。

就像 TDD 先写测试再写代码，EDD 先定义"什么叫好"，再开发"怎么做到好"。
"""

from .metrics import Metric, AccuracyMetric, CompletenessMetric, ActionableMetric
from .test_cases import TestCase, TestCaseRegistry
from .evaluator import Evaluator, EvaluationReport

__all__ = [
    # 指标
    "Metric",
    "AccuracyMetric",
    "CompletenessMetric",
    "ActionableMetric",
    # 测试用例
    "TestCase",
    "TestCaseRegistry",
    # 评估器
    "Evaluator",
    "EvaluationReport",
]

__version__ = "0.1.0"