"""
Harness - 智能体运行环境

Harness 是让 AI 智能体能够可靠工作的整套工程环境。
就像马具让马的力量变得可控，Harness 让 AI 模型的能力变得可预测。

核心隐喻：
    AI 模型 = 野马（强大但不可控）
    Harness = 马具（让力量变得可控可用）
"""

from .tools import ToolRegistry, FileReadTool, CodeSearchTool
from .format import StructuredOutput, CodeReviewResult, Finding
from .guardrails import Guardrail, TimeoutGuard, RetryGuard, ValidationGuard
from .context import ContextManager, ContextWindow

__all__ = [
    # 工具
    "ToolRegistry",
    "FileReadTool", 
    "CodeSearchTool",
    # 格式
    "StructuredOutput",
    "CodeReviewResult",
    "Finding",
    # 护栏
    "Guardrail",
    "TimeoutGuard",
    "RetryGuard",
    "ValidationGuard",
    # 上下文
    "ContextManager",
    "ContextWindow",
]

__version__ = "0.1.0"