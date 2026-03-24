"""
Metrics - 评估指标

评估指标是 EDD 的核心 —— 它定义了"什么是好"。
好的指标是：
1. 可量化：能给出具体分数
2. 可解释：知道为什么得分
3. 可操作：知道怎么改进

核心 EDD 原则：
评估指标要在开发功能之前定义好。
这样每次迭代都有明确的"北极星"指引方向。
"""

from __future__ import annotations
from typing import Any, Optional
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class MetricCategory(Enum):
    """指标类别"""
    QUALITY = "quality"        # 质量指标
    PERFORMANCE = "performance"  # 性能指标
    COST = "cost"             # 成本指标
    SAFETY = "safety"         # 安全指标


@dataclass
class MetricResult:
    """指标评估结果"""
    metric_name: str
    score: float  # 0.0 - 1.0
    max_score: float = 1.0
    details: dict = None
    passed: bool = True
    feedback: str = ""
    
    @property
    def percentage(self) -> float:
        return (self.score / self.max_score) * 100
    
    def __str__(self) -> str:
        status = "✅" if self.passed else "❌"
        return f"{status} {self.metric_name}: {self.percentage:.1f}%"


class Metric(ABC):
    """
    指标基类
    
    所有评估指标都继承此类。
    指标是 EDD 的"度量尺"——它告诉你当前表现如何。
    """
    
    name: str
    description: str
    category: MetricCategory
    threshold: float = 0.7  # 通过阈值
    
    @abstractmethod
    def evaluate(self, prediction: Any, ground_truth: Any) -> MetricResult:
        """
        评估
        
        Args:
            prediction: 模型预测/智能体输出
            ground_truth: 标准答案/期望结果
        
        Returns:
            MetricResult with score and feedback
        """
        pass
    
    def is_passing(self, score: float) -> bool:
        """判断是否通过"""
        return score >= self.threshold


class AccuracyMetric(Metric):
    """
    准确性指标
    
    评估智能体的发现是否准确。
    例如：报告的 Bug 是否真实存在？
    
    EDD 应用场景：
    - 代码审查：发现的问题是否是真问题？
    - Bug 检测：报告的 Bug 是否可复现？
    - 安全扫描：发现的安全漏洞是否有效？
    """
    
    name = "accuracy"
    description = "评估发现的准确性：报告的问题是否真实存在？"
    category = MetricCategory.QUALITY
    threshold = 0.8
    
    def evaluate(self, prediction: list, ground_truth: list) -> MetricResult:
        """
        评估准确性
        
        Args:
            prediction: 智能体发现的问题列表
            ground_truth: 真实存在的问题列表
        
        Returns:
            准确性评分
        """
        if not prediction:
            return MetricResult(
                metric_name=self.name,
                score=0.0,
                passed=False,
                feedback="No predictions to evaluate"
            )
        
        # 计算 true positives, false positives
        prediction_set = set(p if isinstance(p, str) else p.get("id", str(p)) 
                           for p in prediction)
        truth_set = set(t if isinstance(t, str) else t.get("id", str(t)) 
                       for t in ground_truth)
        
        true_positives = len(prediction_set & truth_set)
        false_positives = len(prediction_set - truth_set)
        
        # 准确率 = 正确发现 / 总发现
        accuracy = true_positives / len(prediction_set) if prediction_set else 0
        
        # 召回率 = 正确发现 / 总真实问题
        recall = true_positives / len(truth_set) if truth_set else 0
        
        # F1 分数
        f1 = 2 * accuracy * recall / (accuracy + recall) if (accuracy + recall) > 0 else 0
        
        passed = self.is_passing(accuracy)
        
        feedback_parts = []
        if false_positives > 0:
            feedback_parts.append(f"Found {false_positives} false positives (incorrect reports)")
        if true_positives < len(truth_set):
            feedback_parts.append(f"Missed {len(truth_set) - true_positives} real issues")
        
        return MetricResult(
            metric_name=self.name,
            score=accuracy,
            details={
                "true_positives": true_positives,
                "false_positives": false_positives,
                "recall": recall,
                "f1": f1
            },
            passed=passed,
            feedback="; ".join(feedback_parts) if feedback_parts else "All findings are accurate!"
        )


class CompletenessMetric(Metric):
    """
    完整性指标
    
    评估智能体是否发现了所有应该发现的问题。
    
    EDD 应用场景：
    - 代码审查：是否漏掉明显的问题？
    - 测试覆盖：是否覆盖所有边界情况？
    - 需求分析：是否考虑所有功能点？
    """
    
    name = "completeness"
    description = "评估发现的完整性：是否发现了所有应该发现的问题？"
    category = MetricCategory.QUALITY
    threshold = 0.7
    
    def evaluate(self, prediction: list, ground_truth: list) -> MetricResult:
        """
        评估完整性
        
        Args:
            prediction: 智能体发现的问题列表
            ground_truth: 应该发现的问题列表
        
        Returns:
            完整性评分（召回率）
        """
        if not ground_truth:
            return MetricResult(
                metric_name=self.name,
                score=1.0,
                passed=True,
                feedback="No issues expected, completeness check passed"
            )
        
        prediction_set = set(p if isinstance(p, str) else p.get("id", str(p)) 
                           for p in prediction)
        truth_set = set(t if isinstance(t, str) else t.get("id", str(t)) 
                       for t in ground_truth)
        
        found = len(prediction_set & truth_set)
        total = len(truth_set)
        
        recall = found / total if total > 0 else 1.0
        passed = self.is_passing(recall)
        
        missed = truth_set - prediction_set
        
        return MetricResult(
            metric_name=self.name,
            score=recall,
            details={
                "found": found,
                "total_expected": total,
                "missed_count": len(missed),
                "missed_items": list(missed)[:5]  # 只显示前5个
            },
            passed=passed,
            feedback=f"Found {found}/{total} expected issues. " + 
                    (f"Missed: {list(missed)[:3]}" if missed else "All issues found!")
        )


class ActionableMetric(Metric):
    """
    可操作性指标
    
    评估智能体的建议是否可操作。
    一个好的建议应该：
    1. 具体明确（不是"优化代码"而是"将 O(n²) 改为 O(n)"）
    2. 有上下文（指出具体位置）
    3. 可执行（开发者知道怎么做）
    
    EDD 应用场景：
    - 代码审查：建议是否真的能帮助开发者？
    - Bug 报告：是否足够详细让人能复现和修复？
    """
    
    name = "actionable"
    description = "评估建议的可操作性：开发者能否根据建议采取行动？"
    category = MetricCategory.QUALITY
    threshold = 0.75
    
    def evaluate(self, prediction: list, ground_truth: Any = None) -> MetricResult:
        """
        评估可操作性
        
        Args:
            prediction: 建议/发现列表
            ground_truth: 不需要（基于启发式规则评估）
        
        Returns:
            可操作性评分
        """
        if not prediction:
            return MetricResult(
                metric_name=self.name,
                score=0.0,
                passed=False,
                feedback="No suggestions to evaluate"
            )
        
        scores = []
        feedback_parts = []
        
        for i, finding in enumerate(prediction):
            score = self._evaluate_single_finding(finding)
            scores.append(score)
            
            if score < 0.5:
                feedback_parts.append(f"Finding {i+1} lacks actionable details")
        
        avg_score = sum(scores) / len(scores)
        passed = self.is_passing(avg_score)
        
        return MetricResult(
            metric_name=self.name,
            score=avg_score,
            details={
                "individual_scores": scores,
                "average": avg_score
            },
            passed=passed,
            feedback="; ".join(feedback_parts) if feedback_parts else 
                    "All suggestions are actionable!"
        )
    
    def _evaluate_single_finding(self, finding: dict | str) -> float:
        """
        评估单个发现的可操作性
        
        启发式规则：
        - 有行号：+0.3
        - 有具体建议：+0.4
        - 有代码片段：+0.3
        """
        if isinstance(finding, str):
            # 字符串形式的发现，检查是否包含关键信息
            score = 0.3  # 基础分
            if "line" in finding.lower() or "行" in finding:
                score += 0.3
            if "suggest" in finding.lower() or "建议" in finding:
                score += 0.4
            return min(score, 1.0)
        
        # 字典形式的发现
        score = 0.0
        
        if "line" in finding or "位置" in finding:
            score += 0.3
        
        if "suggestion" in finding or "建议" in finding:
            suggestion = finding.get("suggestion") or finding.get("建议", "")
            if len(suggestion) > 10:  # 建议有实质内容
                score += 0.4
        
        if "code_snippet" in finding or "代码" in finding:
            score += 0.3
        
        return min(score, 1.0)


class LatencyMetric(Metric):
    """
    延迟指标
    
    评估响应时间是否在可接受范围内。
    
    EDD 应用场景：
    - 实时系统：响应是否够快？
    - 用户体验：等待时间是否可接受？
    """
    
    name = "latency"
    description = "评估响应延迟"
    category = MetricCategory.PERFORMANCE
    threshold = 0.8
    
    def __init__(self, max_latency_ms: float = 5000):
        self.max_latency_ms = max_latency_ms
    
    def evaluate(self, latency_ms: float, ground_truth: Any = None) -> MetricResult:
        """评估延迟"""
        if latency_ms <= self.max_latency_ms:
            score = 1.0
        else:
            # 超过阈值，线性衰减
            score = max(0, 1 - (latency_ms - self.max_latency_ms) / self.max_latency_ms)
        
        passed = latency_ms <= self.max_latency_ms
        
        return MetricResult(
            metric_name=self.name,
            score=score,
            details={
                "latency_ms": latency_ms,
                "max_latency_ms": self.max_latency_ms
            },
            passed=passed,
            feedback=f"Latency: {latency_ms:.0f}ms (max: {self.max_latency_ms:.0f}ms)"
        )


class CostMetric(Metric):
    """
    成本指标
    
    评估每次调用的成本是否在预算内。
    
    EDD 应用场景：
    - API 调用：Token 成本是否可控？
    - 批量处理：总体成本是否在预算内？
    """
    
    name = "cost"
    description = "评估调用成本"
    category = MetricCategory.COST
    threshold = 0.9
    
    def __init__(self, max_cost_usd: float = 0.1):
        self.max_cost_usd = max_cost_usd
    
    def evaluate(self, cost_usd: float, ground_truth: Any = None) -> MetricResult:
        """评估成本"""
        if cost_usd <= self.max_cost_usd:
            score = 1.0
        else:
            score = max(0, 1 - (cost_usd - self.max_cost_usd) / self.max_cost_usd)
        
        passed = cost_usd <= self.max_cost_usd
        
        return MetricResult(
            metric_name=self.name,
            score=score,
            details={
                "cost_usd": cost_usd,
                "max_cost_usd": self.max_cost_usd
            },
            passed=passed,
            feedback=f"Cost: ${cost_usd:.4f} (max: ${self.max_cost_usd:.4f})"
        )