"""
EDD 演示

展示 EDD（评估驱动开发）的核心流程：
1. 定义评估指标
2. 构建测试用例
3. 运行评估
4. 分析报告
5. 指导改进
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from edd.metrics import (
    Metric, MetricResult, AccuracyMetric, 
    CompletenessMetric, ActionableMetric
)
from edd.test_cases import (
    TestCase, TestCaseCategory, Difficulty, 
    TestCaseRegistry, create_code_review_test_cases
)
from edd.evaluator import Evaluator, EvaluationReport, mock_code_review_agent

# 导入智能体
from agent.code_reviewer import CodeReviewAgent


def demo_metrics():
    """演示评估指标"""
    print("\n" + "="*60)
    print("📊 EDD 指标演示")
    print("="*60)
    
    # 准确性指标
    print("\n🎯 准确性指标 (AccuracyMetric):")
    print("   问题：智能体报告的问题是否真实存在？")
    
    accuracy = AccuracyMetric()
    
    # 测试用例：智能体发现了 3 个问题，其中 2 个是真的
    predictions = [
        {"id": "sql_injection"},
        {"id": "null_pointer"},
        {"id": "false_positive"}  # 误报
    ]
    ground_truth = [
        {"id": "sql_injection"},
        {"id": "null_pointer"}
    ]
    
    result = accuracy.evaluate(predictions, ground_truth)
    print(f"   {result}")
    print(f"   详细: TP={result.details['true_positives']}, "
          f"FP={result.details['false_positives']}, "
          f"召回率={result.details['recall']:.2f}")
    
    # 完整性指标
    print("\n🔍 完整性指标 (CompletenessMetric):")
    print("   问题：智能体是否发现了所有应该发现的问题？")
    
    completeness = CompletenessMetric()
    result = completeness.evaluate(predictions, ground_truth)
    print(f"   {result}")
    print(f"   发现: {result.details['found']}/{result.details['total_expected']}")
    
    # 可操作性指标
    print("\n💡 可操作性指标 (ActionableMetric):")
    print("   问题：建议是否具体、可操作？")
    
    actionable = ActionableMetric()
    
    findings = [
        {"line": 10, "suggestion": "使用参数化查询替代字符串拼接"},
        {"line": 25, "suggestion": "添加 null 检查"},  # 具体建议
        {"line": 30, "suggestion": "修复"}  # 不够具体
    ]
    
    result = actionable.evaluate(findings)
    print(f"   {result}")
    print(f"   平均分: {result.details['average']:.2f}")


def demo_test_cases():
    """演示测试用例"""
    print("\n" + "="*60)
    print("📝 EDD 测试用例演示")
    print("="*60)
    
    # 加载预定义的测试用例
    registry = create_code_review_test_cases()
    
    print(f"\n总测试用例: {len(registry.list_all())}")
    
    # 按类别统计
    print("\n按类别分布:")
    for category in TestCaseCategory:
        count = len(registry.filter_by_category(category))
        print(f"  {category.value}: {count}")
    
    # 按难度统计
    print("\n按难度分布:")
    for difficulty in Difficulty:
        count = len(registry.filter_by_difficulty(difficulty))
        print(f"  {difficulty.value}: {count}")
    
    # 展示一个具体测试用例
    print("\n📄 示例测试用例 (CR001 - SQL 注入检测):")
    tc = registry.get("CR001")
    if tc:
        print(f"  名称: {tc.name}")
        print(f"  描述: {tc.description}")
        print(f"  类别: {tc.category.value}")
        print(f"  难度: {tc.difficulty.value}")
        print(f"  标签: {tc.tags}")
        print(f"\n  输入代码:")
        for line in tc.input.strip().split('\n'):
            print(f"    {line}")
        print(f"\n  预期发现: {tc.expected_output}")


def demo_evaluator():
    """演示评估流程"""
    print("\n" + "="*60)
    print("🔄 EDD 评估流程演示")
    print("="*60)
    
    # 创建评估器
    evaluator = Evaluator(
        metrics=[
            AccuracyMetric(),
            CompletenessMetric(),
            ActionableMetric()
        ],
        test_cases=create_code_review_test_cases(),
        name="代码审查智能体评估"
    )
    
    # 使用模拟智能体
    print("\n运行评估（使用模拟智能体）...")
    print("-" * 40)
    
    report = evaluator.run(mock_code_review_agent, verbose=True)
    
    # 打印完整报告
    print("\n" + report.summary())


def demo_edd_workflow():
    """演示完整 EDD 工作流"""
    print("\n" + "="*60)
    print("🚀 EDD 完整工作流")
    print("="*60)
    
    print("""
    EDD 开发循环:

    ┌─────────────────────────────────────────────────────┐
    │                                                     │
    │   1. 定义评估指标                                   │
    │      ├── 准确率: 发现的问题是否真实？               │
    │      ├── 完整性: 是否发现所有问题？                 │
    │      └── 可操作性: 建议是否具体？                   │
    │                    ↓                                │
    │   2. 构建测试用例                                   │
    │      ├── 正常场景 (happy path)                      │
    │      ├── 边界情况 (edge cases)                      │
    │      └── 失败场景 (failure cases)                   │
    │                    ↓                                │
    │   3. 开发智能体                                     │
    │      └── 在评估约束下迭代                           │
    │                    ↓                                │
    │   4. 运行评估                                       │
    │      └── 获取分数和反馈                             │
    │                    ↓                                │
    │   5. 分析改进                                       │
    │      ├── 哪里做得好？                               │
    │      ├── 哪里需要改进？                             │
    │      └── 下一步做什么？                             │
    │                    ↓                                │
    │   6. 迭代优化 → 回到步骤 3                          │
    │                                                     │
    └─────────────────────────────────────────────────────┘

    核心原则:
    ┌─────────────────────────────────────────────────────┐
    │  先定义"什么叫好"，再开发"怎么做到好"               │
    │                                                     │
    │  评估体系 = 开发的"北极星"                          │
    │  它告诉你方向对不对、距离目标还有多远               │
    └─────────────────────────────────────────────────────┘
    """)


def demo_comparison():
    """对比演示：有 EDD vs 无 EDD"""
    print("\n" + "="*60)
    print("⚔️ 有 EDD vs 无 EDD")
    print("="*60)
    
    print("""
    ❌ 无 EDD 的开发:

    开发功能 → 上线 → 用户反馈问题 → 修复
         ↑__________________________|
           (问题：周期长、反馈慢、难以量化改进)


    ✅ 有 EDD 的开发:

    定义评估 → 开发功能 → 评估 → 分析改进 → 再开发
         ↑__________________________|
           (优势：周期短、反馈快、可量化追踪)


    📊 数据对比:

    ┌───────────────────┬────────────┬────────────┐
    │ 指标              │ 无 EDD     │ 有 EDD     │
    ├───────────────────┼────────────┼────────────┤
    │ 问题发现时间      │ 上线后     │ 开发中     │
    │ 反馈周期          │ 天/周级    │ 分钟级     │
    │ 改进可追踪性      │ ❌ 无      │ ✅ 有      │
    │ 回归风险          │ 高         │ 低         │
    │ 团队协作          │ 模糊       │ 清晰       │
    └───────────────────┴────────────┴────────────┘
    """)


def main():
    """运行所有演示"""
    print("\n" + "="*60)
    print("  EDD 演示 - 评估驱动开发")
    print("="*60)
    
    demo_metrics()
    demo_test_cases()
    demo_evaluator()
    demo_edd_workflow()
    demo_comparison()
    
    print("\n" + "="*60)
    print("✅ EDD 演示完成!")
    print("   EDD = 先写评估，再开发功能")
    print("   评估体系是开发的'北极星'")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()