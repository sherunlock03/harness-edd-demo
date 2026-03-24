"""
Agent - 智能体实现

这里实现一个代码审查智能体，展示 Harness 和 EDD 如何协同工作。
"""

from __future__ import annotations
from typing import Any, Optional
from dataclasses import dataclass

# 导入 Harness 组件
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness.tools import ToolRegistry, FileReadTool, CodeSearchTool
from harness.format import CodeReviewResult, Finding, FindingType, Severity, StructuredOutput
from harness.guardrails import TimeoutGuard, RetryGuard, GuardrailError
from harness.context import ContextManager


@dataclass
class AgentConfig:
    """智能体配置"""
    name: str = "Code Review Agent"
    version: str = "0.1.0"
    max_findings: int = 10
    timeout_seconds: float = 30.0
    max_retries: int = 3


class CodeReviewAgent:
    """
    代码审查智能体
    
    这个智能体展示了 Harness 和 EDD 的协同：
    - Harness 提供可靠的运行环境（工具、护栏、格式）
    - EDD 提供评估标准（准确率、完整性、可操作性）
    
    使用方式：
    ```python
    agent = CodeReviewAgent()
    result = agent.review("path/to/file.py")
    print(result)
    ```
    """
    
    def __init__(self, config: Optional[AgentConfig] = None):
        self.config = config or AgentConfig()
        
        # 初始化 Harness 组件
        self._init_harness()
    
    def _init_harness(self) -> None:
        """初始化 Harness 环境"""
        # 工具注册表
        self.tools = ToolRegistry()
        self.tools.register(FileReadTool(max_lines=100))
        self.tools.register(CodeSearchTool(max_results=50))
        
        # 护栏
        self.timeout_guard = TimeoutGuard(self.config.timeout_seconds)
        self.retry_guard = RetryGuard(max_attempts=self.config.max_retries)
        
        # 上下文管理器
        self.context = ContextManager()
    
    def review(self, code: str, file_path: str = "unknown") -> CodeReviewResult:
        """
        审查代码
        
        这是智能体的主要入口。它展示了一个完整的 Harness 工作流：
        1. 输入验证
        2. 工具调用（有护栏保护）
        3. 结构化输出
        4. 错误处理
        """
        # 初始化结果
        result = CodeReviewResult(
            file_path=file_path,
            summary="Code review completed"
        )
        
        # 应用护栏
        try:
            with self.timeout_guard:
                findings = self._analyze_code(code)
                
                for finding_data in findings[:self.config.max_findings]:
                    finding = Finding(
                        type=FindingType(finding_data.get("type", "bug")),
                        severity=Severity(finding_data.get("severity", "warning")),
                        line=finding_data.get("line", 1),
                        message=finding_data.get("message", ""),
                        suggestion=finding_data.get("suggestion", "")
                    )
                    result.add_finding(finding)
        
        except GuardrailError as e:
            # 护栏捕获的错误 - 返回有意义的错误信息
            result.summary = f"Review failed: {e.message}"
            result.overall_score = 0
            result.passed = False
        
        return result
    
    def review_file(self, file_path: str) -> CodeReviewResult:
        """
        审查文件
        
        展示如何使用 Harness 工具：
        1. 用 FileReadTool 读取文件
        2. 工具自动处理行号、截断等
        """
        # 使用工具读取文件
        read_result = self.tools.execute("file_read", filepath=file_path)
        
        if not read_result.success:
            return CodeReviewResult(
                file_path=file_path,
                summary=f"Failed to read file: {read_result.error}",
                overall_score=0,
                passed=False
            )
        
        # 审查内容
        code = read_result.data
        return self.review(code, file_path)
    
    def _analyze_code(self, code: str) -> list[dict]:
        """
        分析代码（核心逻辑）
        
        这是一个简化的实现，实际项目中会：
        1. 调用 LLM API
        2. 使用 AST 解析
        3. 集成静态分析工具
        """
        findings = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # SQL 注入检测
            if "SELECT" in line and ("' + " in line or '" + ' in line or 'f"' in line):
                findings.append({
                    "type": "security",
                    "severity": "critical",
                    "line": i,
                    "message": "Potential SQL injection vulnerability",
                    "suggestion": "Use parameterized queries with placeholders",
                    "code_snippet": line.strip()[:50]
                })
            
            # eval() 检测
            if "eval(" in line:
                findings.append({
                    "type": "security",
                    "severity": "critical",
                    "line": i,
                    "message": "Use of eval() is dangerous",
                    "suggestion": "Use ast.literal_eval() or json.loads() instead",
                    "code_snippet": line.strip()[:50]
                })
            
            # 硬编码密码
            if any(pw in line.lower() for pw in ["password =", "passwd =", "pwd ="]):
                if '"' in line or "'" in line:
                    findings.append({
                        "type": "security",
                        "severity": "critical",
                        "line": i,
                        "message": "Hardcoded credential detected",
                        "suggestion": "Use environment variables or secret management",
                        "code_snippet": line.strip()[:50]
                    })
            
            # 空指针风险
            if ".get(" in line and ("for " in lines[min(i, len(lines)-1)] if i < len(lines) else ""):
                next_line = lines[i] if i < len(lines) else ""
                if "for " in next_line:
                    findings.append({
                        "type": "bug",
                        "severity": "warning",
                        "line": i + 1,
                        "message": "Possible NoneType iteration",
                        "suggestion": "Add null check: if result: for item in result",
                        "code_snippet": next_line.strip()[:50]
                    })
            
            # exec() 检测
            if "exec(" in line:
                findings.append({
                    "type": "security",
                    "severity": "critical",
                    "line": i,
                    "message": "Use of exec() is dangerous",
                    "suggestion": "Avoid dynamic code execution; use safer alternatives",
                    "code_snippet": line.strip()[:50]
                })
            
            # TODO 检测（风格问题）
            if "TODO" in line or "FIXME" in line:
                findings.append({
                    "type": "style",
                    "severity": "info",
                    "line": i,
                    "message": "Unresolved TODO/FIXME comment",
                    "suggestion": "Address or remove the TODO comment",
                    "code_snippet": line.strip()[:50]
                })
        
        return findings
    
    def get_tools_description(self) -> str:
        """获取工具描述（供 LLM 了解可用工具）"""
        tools = self.tools.list_tools()
        lines = ["Available tools:"]
        for tool in tools:
            lines.append(f"  - {tool['name']}: {tool['description']}")
        return "\n".join(lines)


# 创建默认智能体实例
def create_default_agent() -> CodeReviewAgent:
    """创建默认配置的智能体"""
    return CodeReviewAgent()