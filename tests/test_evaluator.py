"""
EDD 评估器测试

展示如何对评估流程本身进行测试。
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from edd.metrics import AccuracyMetric, CompletenessMetric, ActionableMetric, MetricResult
from edd.test_cases import TestCase, TestCaseCategory, Difficulty, TestCaseRegistry
from edd.evaluator import Evaluator, EvaluationReport, SingleEvaluationResult


class TestAccuracyMetric:
    """准确性指标测试"""
    
    def test_perfect_accuracy(self):
        """完美准确率"""
        metric = AccuracyMetric()
        predictions = [{"id": "a"}, {"id": "b"}]
        ground_truth = [{"id": "a"}, {"id": "b"}]
        
        result = metric.evaluate(predictions, ground_truth)
        
        assert result.passed is True
        assert result.score == 1.0
    
    def test_partial_accuracy(self):
        """部分准确率"""
        metric = AccuracyMetric()
        predictions = [{"id": "a"}, {"id": "b"}, {"id": "c"}]  # c 是误报
        ground_truth = [{"id": "a"}, {"id": "b"}]
        
        result = metric.evaluate(predictions, ground_truth)
        
        assert result.score == 2/3  # 2 个正确，1 个错误
        assert result.details["false_positives"] == 1
    
    def test_no_predictions(self):
        """无预测"""
        metric = AccuracyMetric()
        result = metric.evaluate([], [{"id": "a"}])
        
        assert result.passed is False
        assert result.score == 0.0


class TestCompletenessMetric:
    """完整性指标测试"""
    
    def test_perfect_completeness(self):
        """完美完整性"""
        metric = CompletenessMetric()
        predictions = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
        ground_truth = [{"id": "a"}, {"id": "b"}]
        
        result = metric.evaluate(predictions, ground_truth)
        
        assert result.passed is True
        assert result.score == 1.0  # 找到了所有真实问题
    
    def test_partial_completeness(self):
        """部分完整性"""
        metric = CompletenessMetric()
        predictions = [{"id": "a"}]
        ground_truth = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
        
        result = metric.evaluate(predictions, ground_truth)
        
        assert result.score == 1/3  # 只找到 1/3
        assert result.details["missed_count"] == 2
    
    def test_empty_ground_truth(self):
        """无期望问题"""
        metric = CompletenessMetric()
        result = metric.evaluate([], [])
        
        assert result.passed is True
        assert result.score == 1.0


class TestActionableMetric:
    """可操作性指标测试"""
    
    def test_actionable_findings(self):
        """可操作的发现"""
        metric = ActionableMetric()
        findings = [
            {"line": 10, "suggestion": "使用参数化查询替代字符串拼接"},
            {"line": 25, "suggestion": "添加 null 检查: if result is not None"}
        ]
        
        result = metric.evaluate(findings)
        
        assert result.passed is True
        assert result.score > 0.7
    
    def test_vague_findings(self):
        """模糊的发现"""
        metric = ActionableMetric()
        findings = [
            {"message": "有问题"},  # 无行号，无建议
        ]
        
        result = metric.evaluate(findings)
        
        assert result.score < 0.5


class TestEvaluator:
    """评估器测试"""
    
    def test_evaluator_run(self):
        """运行评估"""
        # 创建测试用例
        registry = TestCaseRegistry()
        registry.register(TestCase(
            id="test_1",
            name="Test Case 1",
            description="A test case",
            input="code here",
            expected_output=[{"id": "bug"}],
            category=TestCaseCategory.HAPPY_PATH
        ))
        
        # 创建评估器
        evaluator = Evaluator(
            metrics=[AccuracyMetric()],
            test_cases=registry,
            name="Test Evaluation"
        )
        
        # 定义一个简单的智能体函数
        def agent_fn(code):
            return [{"id": "bug"}]  # 完美匹配
        
        # 运行评估
        report = evaluator.run(agent_fn)
        
        assert report.total_tests == 1
        assert report.passed_tests == 1
        assert report.pass_rate == 1.0
    
    def test_evaluator_with_failure(self):
        """评估失败场景"""
        registry = TestCaseRegistry()
        registry.register(TestCase(
            id="test_1",
            name="Test",
            description="Test",
            input="code",
            expected_output=[{"id": "a"}, {"id": "b"}]
        ))
        
        evaluator = Evaluator(
            metrics=[CompletenessMetric()],
            test_cases=registry
        )
        
        def agent_fn(code):
            return [{"id": "a"}]  # 漏掉了 b
        
        report = evaluator.run(agent_fn)
        
        # 完整性测试应该失败（只找到一半）
        assert report.passed_tests == 0


class TestEvaluationReport:
    """评估报告测试"""
    
    def test_report_summary(self):
        """报告摘要"""
        report = EvaluationReport(name="Test")
        
        # 添加一些结果
        result = SingleEvaluationResult(
            test_case_id="test_1",
            test_case_name="Test",
            input_data="input",
            expected_output="expected",
            actual_output="actual"
        )
        result.metric_results.append(MetricResult(
            metric_name="accuracy",
            score=0.9,
            passed=True
        ))
        report.results.append(result)
        
        summary = report.summary()
        
        assert "Test" in summary
        assert "1" in summary  # 1 test
        assert "100%" in summary  # 100% pass rate


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])