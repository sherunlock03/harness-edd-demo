"""
Evaluator - 评估流程

评估器是 EDD 的"执行引擎"——它运行评估、收集结果、生成报告。
评估流程是 EDD 的核心闭环：

1. 加载测试用例
2. 运行智能体/模型
3. 收集输出
4. 应用评估指标
5. 生成报告
6. 指导改进方向
"""

from __future__ import annotations
from typing import Any, Callable, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json
import time

from .metrics import Metric, MetricResult
from .test_cases import TestCase, TestCaseRegistry


@dataclass
class SingleEvaluationResult:
    """单个测试用例的评估结果"""
    test_case_id: str
    test_case_name: str
    input_data: Any
    expected_output: Any
    actual_output: Optional[Any] = None
    metric_results: list[MetricResult] = field(default_factory=list)
    latency_ms: float = 0.0
    error: Optional[str] = None
    
    @property
    def passed(self) -> bool:
        """是否通过（所有指标都通过）"""
        return all(r.passed for r in self.metric_results)
    
    @property
    def average_score(self) -> float:
        """平均分数"""
        if not self.metric_results:
            return 0.0
        return sum(r.score for r in self.metric_results) / len(self.metric_results)
    
    def to_dict(self) -> dict:
        return {
            "test_case_id": self.test_case_id,
            "test_case_name": self.test_case_name,
            "input_data": str(self.input_data)[:200],  # 截断
            "expected_output": str(self.expected_output)[:200],
            "actual_output": str(self.actual_output)[:200],
            "metric_results": [
                {"name": r.metric_name, "score": r.score, "passed": r.passed}
                for r in self.metric_results
            ],
            "latency_ms": self.latency_ms,
            "error": self.error,
            "passed": self.passed,
            "average_score": self.average_score
        }


@dataclass
class EvaluationReport:
    """
    评估报告
    
    这是 EDD 的"成绩单"——它告诉你：
    - 整体表现如何
    - 哪里做得好
    - 哪里需要改进
    - 下一步应该做什么
    """
    
    name: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    results: list[SingleEvaluationResult] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    
    @property
    def total_tests(self) -> int:
        return len(self.results)
    
    @property
    def passed_tests(self) -> int:
        return sum(1 for r in self.results if r.passed)
    
    @property
    def failed_tests(self) -> int:
        return self.total_tests - self.passed_tests
    
    @property
    def pass_rate(self) -> float:
        return self.passed_tests / self.total_tests if self.total_tests > 0 else 0
    
    @property
    def average_latency_ms(self) -> float:
        if not self.results:
            return 0
        return sum(r.latency_ms for r in self.results) / len(self.results)
    
    def get_metric_summaries(self) -> dict[str, dict]:
        """获取各指标的汇总"""
        metric_data = {}
        
        for result in self.results:
            for mr in result.metric_results:
                if mr.metric_name not in metric_data:
                    metric_data[mr.metric_name] = {
                        "scores": [],
                        "passed_count": 0,
                        "total_count": 0
                    }
                
                metric_data[mr.metric_name]["scores"].append(mr.score)
                metric_data[mr.metric_name]["total_count"] += 1
                if mr.passed:
                    metric_data[mr.metric_name]["passed_count"] += 1
        
        # 计算平均值
        for name, data in metric_data.items():
            data["average_score"] = sum(data["scores"]) / len(data["scores"])
            data["pass_rate"] = data["passed_count"] / data["total_count"]
        
        return metric_data
    
    def get_recommendations(self) -> list[str]:
        """生成改进建议"""
        recommendations = []
        
        metric_summaries = self.get_metric_summaries()
        
        for metric_name, data in metric_summaries.items():
            if data["average_score"] < 0.7:
                recommendations.append(
                    f"📊 Improve {metric_name}: current average {data['average_score']:.1%}"
                )
        
        # 分析失败的测试
        failed_results = [r for r in self.results if not r.passed]
        if failed_results:
            categories = {}
            for r in failed_results:
                # 简化：按错误模式分类
                categories["failed_tests"] = categories.get("failed_tests", 0) + 1
            
            recommendations.append(
                f"🔍 Review {len(failed_results)} failed test cases for patterns"
            )
        
        if self.average_latency_ms > 5000:
            recommendations.append(
                f"⚡ Optimize performance: average latency {self.average_latency_ms:.0f}ms"
            )
        
        if not recommendations:
            recommendations.append("🎉 All metrics passing! Consider adding harder test cases.")
        
        return recommendations
    
    def summary(self) -> str:
        """生成摘要字符串"""
        lines = [
            f"{'='*60}",
            f"📊 Evaluation Report: {self.name}",
            f"{'='*60}",
            f"Timestamp: {self.timestamp}",
            f"",
            f"📈 Overall Results:",
            f"  Total Tests: {self.total_tests}",
            f"  Passed: {self.passed_tests} ✅",
            f"  Failed: {self.failed_tests} ❌",
            f"  Pass Rate: {self.pass_rate:.1%}",
            f"  Avg Latency: {self.average_latency_ms:.0f}ms",
            f"",
            f"📊 Metric Breakdown:",
        ]
        
        for metric_name, data in self.get_metric_summaries().items():
            bar = "█" * int(data["average_score"] * 10) + "░" * (10 - int(data["average_score"] * 10))
            status = "✅" if data["pass_rate"] >= 0.7 else "❌"
            lines.append(f"  {status} {metric_name}: {data['average_score']:.1%} |{bar}|")
        
        lines.append(f"")
        lines.append(f"💡 Recommendations:")
        for rec in self.get_recommendations():
            lines.append(f"  {rec}")
        
        lines.append(f"{'='*60}")
        
        return "\n".join(lines)
    
    def to_json(self) -> str:
        """导出为 JSON"""
        return json.dumps({
            "name": self.name,
            "timestamp": self.timestamp,
            "summary": {
                "total_tests": self.total_tests,
                "passed": self.passed_tests,
                "failed": self.failed_tests,
                "pass_rate": self.pass_rate,
                "average_latency_ms": self.average_latency_ms
            },
            "metric_summaries": self.get_metric_summaries(),
            "recommendations": self.get_recommendations(),
            "results": [r.to_dict() for r in self.results],
            "metadata": self.metadata
        }, indent=2, ensure_ascii=False)


class Evaluator:
    """
    评估器
    
    EDD 的核心组件——它执行评估流程，生成报告。
    
    使用方式：
    ```python
    evaluator = Evaluator(
        metrics=[AccuracyMetric(), CompletenessMetric()],
        test_cases=test_registry
    )
    
    report = evaluator.run(my_agent_function)
    print(report.summary())
    ```
    """
    
    def __init__(
        self,
        metrics: list[Metric],
        test_cases: TestCaseRegistry | list[TestCase],
        name: str = "Evaluation"
    ):
        self.metrics = metrics
        self.name = name
        
        if isinstance(test_cases, TestCaseRegistry):
            self.test_cases = test_cases.list_all()
        else:
            self.test_cases = test_cases
    
    def run(
        self,
        agent_fn: Callable[[Any], Any],
        test_ids: list[str] | None = None,
        verbose: bool = False
    ) -> EvaluationReport:
        """
        运行评估
        
        Args:
            agent_fn: 智能体/模型函数，接受输入，返回输出
            test_ids: 指定要运行的测试 ID（None 表示全部）
            verbose: 是否打印详细信息
        
        Returns:
            EvaluationReport
        """
        report = EvaluationReport(name=self.name)
        
        # 筛选测试用例
        tests_to_run = self.test_cases
        if test_ids:
            tests_to_run = [tc for tc in self.test_cases if tc.id in test_ids]
        
        if verbose:
            print(f"Running {len(tests_to_run)} test cases...")
        
        for test_case in tests_to_run:
            if verbose:
                print(f"  Testing: {test_case.id} - {test_case.name}")
            
            result = self._run_single(test_case, agent_fn, verbose)
            report.results.append(result)
        
        return report
    
    def _run_single(
        self,
        test_case: TestCase,
        agent_fn: Callable,
        verbose: bool
    ) -> SingleEvaluationResult:
        """运行单个测试用例"""
        result = SingleEvaluationResult(
            test_case_id=test_case.id,
            test_case_name=test_case.name,
            input_data=test_case.input,
            expected_output=test_case.expected_output,
            actual_output=None  # 初始化为 None，执行后更新
        )
        
        # 执行并计时
        start_time = time.time()
        try:
            result.actual_output = agent_fn(test_case.input)
        except Exception as e:
            result.error = str(e)
            if verbose:
                print(f"    ❌ Error: {e}")
        result.latency_ms = (time.time() - start_time) * 1000
        
        # 应用评估指标
        if result.error is None:
            for metric in self.metrics:
                try:
                    metric_result = metric.evaluate(
                        result.actual_output,
                        test_case.expected_output
                    )
                    result.metric_results.append(metric_result)
                    
                    if verbose:
                        status = "✅" if metric_result.passed else "❌"
                        print(f"    {status} {metric.name}: {metric_result.score:.2f}")
                except Exception as e:
                    result.metric_results.append(MetricResult(
                        metric_name=metric.name,
                        score=0.0,
                        passed=False,
                        feedback=f"Evaluation error: {e}"
                    ))
        
        return result
    
    def run_single(
        self,
        test_case: TestCase,
        agent_fn: Callable
    ) -> SingleEvaluationResult:
        """运行单个测试（便捷方法）"""
        return self._run_single(test_case, agent_fn, verbose=False)


# ============================================
# 示例：模拟智能体函数
# ============================================

def mock_code_review_agent(code: str) -> list[dict]:
    """
    模拟代码审查智能体
    
    这是一个简化的"智能体"，实际项目中会调用真正的 LLM。
    """
    findings = []
    
    # 简单的关键词检测
    if "eval(" in code:
        findings.append({
            "id": "eval_usage",
            "type": "security",
            "line": code[:code.find("eval(")].count('\n') + 1,
            "message": "Use of eval() is dangerous",
            "suggestion": "Use ast.literal_eval() or json.loads() instead"
        })
    
    if "' + " in code and "SELECT" in code:
        findings.append({
            "id": "sql_injection",
            "type": "security",
            "line": 1,
            "message": "SQL injection vulnerability",
            "suggestion": "Use parameterized queries"
        })
    
    if "password = \"" in code or "password = '" in code:
        findings.append({
            "id": "hardcoded_password",
            "type": "security",
            "line": 1,
            "message": "Hardcoded password detected",
            "suggestion": "Use environment variables or secret management"
        })
    
    if ".get(" in code and "for " in code:
        # 可能的空指针
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            if '.get(' in line:
                findings.append({
                    "id": "null_pointer",
                    "type": "bug",
                    "line": i,
                    "message": "Possible null pointer access",
                    "suggestion": "Add null check before iteration"
                })
                break
    
    return findings


if __name__ == "__main__":
    # 演示评估流程
    from .test_cases import create_code_review_test_cases
    from .metrics import AccuracyMetric, CompletenessMetric, ActionableMetric
    
    # 创建评估器
    evaluator = Evaluator(
        metrics=[
            AccuracyMetric(),
            CompletenessMetric(),
            ActionableMetric()
        ],
        test_cases=create_code_review_test_cases(),
        name="Code Review Agent Evaluation"
    )
    
    # 运行评估
    report = evaluator.run(mock_code_review_agent, verbose=True)
    
    # 打印报告
    print("\n" + report.summary())