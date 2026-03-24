"""
Harness 演示

展示 Harness 的核心组件如何工作：
1. 工具调用（带约束）
2. 护栏保护
3. 结构化输出
4. 上下文管理
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness.tools import FileReadTool, CodeSearchTool, ToolRegistry, create_default_registry
from harness.format import Finding, FindingType, Severity, CodeReviewResult
from harness.guardrails import TimeoutGuard, RetryGuard, GuardrailError, create_default_guardrails
from harness.context import ContextManager, ContextWindow


def demo_tools():
    """演示工具层"""
    print("\n" + "="*60)
    print("🔧 Harness 工具层演示")
    print("="*60)
    
    # 创建工具注册表
    registry = create_default_registry()
    
    # 列出可用工具
    print("\n可用工具:")
    for tool in registry.list_tools():
        print(f"  - {tool['name']}: {tool['description']}")
    
    # 演示文件读取（带约束）
    print("\n📖 文件读取演示（展示 Harness 约束）:")
    file_tool = FileReadTool(max_lines=20)  # 限制 20 行
    
    # 读取自身代码
    result = file_tool.execute(__file__)
    print(f"  读取 {__file__}:")
    print(f"  {result.data[:200]}...")
    if result.hint:
        print(f"  💡 Harness 提示: {result.hint}")
    
    # 演示错误处理
    print("\n❌ 错误处理演示:")
    result = file_tool.execute("/nonexistent/file.py")
    print(f"  结果: {result}")
    print(f"  💡 修复建议: {result.hint}")
    
    # 演示搜索工具（限制结果数量）
    print("\n🔍 搜索工具演示（SWE-agent 关键设计）:")
    search_tool = CodeSearchTool(max_results=5)
    result = search_tool.execute("def ", directory=os.path.dirname(__file__))
    if result.data:
        print(f"  找到 {len(result.data)} 个匹配（限制 5 个）")
        for match in result.data[:3]:
            print(f"    - {match['file']}:{match['line']}")
    if result.hint:
        print(f"  💡 {result.hint}")


def demo_guardrails():
    """演示护栏机制"""
    print("\n" + "="*60)
    print("🛡️ Harness 护栏层演示")
    print("="*60)
    
    import time
    
    # 演示超时护栏
    print("\n⏱️ 超时护栏演示:")
    
    @TimeoutGuard(2).wrap
    def slow_operation():
        time.sleep(5)  # 模拟慢操作
        return "Done"
    
    try:
        result = slow_operation()
        print(f"  结果: {result}")
    except GuardrailError as e:
        print(f"  ❌ 护栏触发: {e}")
    
    # 演示重试护栏
    print("\n🔄 重试护栏演示:")
    
    attempt_count = [0]
    
    @RetryGuard(max_attempts=3, backoff_seconds=0.1).wrap
    def flaky_operation():
        attempt_count[0] += 1
        print(f"    尝试 #{attempt_count[0]}...")
        if attempt_count[0] < 3:
            raise ConnectionError("临时失败")
        return "成功！"
    
    try:
        result = flaky_operation()
        print(f"  ✅ 最终结果: {result}")
    except GuardrailError as e:
        print(f"  ❌ 所有重试失败: {e}")
    
    # 演示组合护栏
    print("\n🔗 组合护栏演示:")
    guards = create_default_guardrails()
    print(f"  默认护栏组合: 超时(30s) + 重试(3次)")


def demo_format():
    """演示格式化输出"""
    print("\n" + "="*60)
    print("📋 Harness 格式层演示")
    print("="*60)
    
    # 创建结构化结果
    result = CodeReviewResult(
        file_path="example.py",
        summary="发现了一些问题"
    )
    
    # 添加发现
    result.add_finding(Finding(
        type=FindingType.SECURITY,
        severity=Severity.CRITICAL,
        line=10,
        message="SQL 注入漏洞",
        suggestion="使用参数化查询",
        code_snippet='query = "SELECT * FROM users WHERE id = " + user_id'
    ))
    
    result.add_finding(Finding(
        type=FindingType.BUG,
        severity=Severity.WARNING,
        line=25,
        message="可能的空指针访问",
        suggestion="添加 null 检查"
    ))
    
    result.add_finding(Finding(
        type=FindingType.STYLE,
        severity=Severity.INFO,
        line=40,
        message="TODO 未解决",
        suggestion="处理或移除 TODO 注释"
    ))
    
    # 打印结果
    print("\n结构化输出:")
    print(result)
    
    # JSON 输出
    print("\nJSON 输出（适合程序处理）:")
    print(result.to_json()[:300] + "...")


def demo_context():
    """演示上下文管理"""
    print("\n" + "="*60)
    print("🧠 Harness 上下文层演示")
    print("="*60)
    
    # 创建上下文窗口
    window = ContextWindow(max_tokens=500)  # 简化：500 字符
    
    print("\n模拟对话历史（展示压缩）:")
    
    # 添加一些对话
    for i in range(10):
        window.add("user", f"这是用户消息 {i+1}，包含一些内容...")
        window.add("assistant", f"这是助手回复 {i+1}，也包含一些内容...")
    
    print(f"  添加了 20 条消息后:")
    print(f"  当前条目数: {len(window.entries)}")
    
    # 检查压缩
    compressed = [e for e in window.entries if e.metadata.get("compressed")]
    print(f"  压缩条目: {len(compressed)}")
    
    if compressed:
        print(f"  压缩内容: {compressed[0].content[:100]}...")
    
    # 演示项目状态管理
    print("\n📁 项目状态管理:")
    ctx = ContextManager(project_path=".")
    
    # 添加任务
    ctx.add_task("实现用户认证")
    ctx.add_task("添加输入验证")
    ctx.add_task("编写单元测试")
    
    # 记录进度
    ctx.log_progress("开始实现认证模块")
    
    # 完成任务
    ctx.complete_task(1, notes="OAuth2 集成完成")
    
    # 获取启动上下文
    print(ctx.get_startup_context())


def demo_full_harness():
    """完整 Harness 演示"""
    print("\n" + "="*60)
    print("🚀 完整 Harness 工作流演示")
    print("="*60)
    
    print("""
    Harness 四层架构:

    ┌─────────────────────────────────────────────┐
    │  🧠 上下文层 - 管理状态和历史              │
    │    ├── ContextWindow (对话历史压缩)         │
    │    └── ContextManager (项目状态持久化)      │
    ├─────────────────────────────────────────────┤
    │  🛡️ 护栏层 - 防止错误级联                  │
    │    ├── TimeoutGuard (超时保护)              │
    │    ├── RetryGuard (重试保护)                │
    │    └── ValidationGuard (验证保护)           │
    ├─────────────────────────────────────────────┤
    │  📋 格式层 - 结构化输出                    │
    │    ├── CodeReviewResult (审查结果)          │
    │    ├── Finding (发现问题)                   │
    │    └── StructuredOutput (输出解析)          │
    ├─────────────────────────────────────────────┤
    │  🔧 工具层 - 智能体能力                    │
    │    ├── FileReadTool (带约束的文件读取)      │
    │    └── CodeSearchTool (限制结果的搜索)      │
    └─────────────────────────────────────────────┘

    核心原则:
    1. 工具有约束，防止上下文淹没
    2. 护栏有提示，帮助智能体恢复
    3. 格式有结构，便于解析处理
    4. 上下文有管理，保持连贯性
    """)


def main():
    """运行所有演示"""
    print("\n" + "="*60)
    print("  Harness 演示 - 让 AI 智能体变得可靠")
    print("="*60)
    
    demo_tools()
    demo_guardrails()
    demo_format()
    demo_context()
    demo_full_harness()
    
    print("\n" + "="*60)
    print("✅ Harness 演示完成!")
    print("   Harness = 工具 + 护栏 + 格式 + 上下文")
    print("   它是让 AI 模型变得可控的'马具'")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()