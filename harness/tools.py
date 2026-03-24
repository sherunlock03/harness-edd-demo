"""
Tools - 工具定义（带约束）

工具是智能体与外部世界交互的接口。
好的工具设计是 Harness 的核心 —— 它决定了智能体能做什么，以及怎么安全地做。

关键原则：
1. 输入输出有明确的类型约束
2. 输出有上限，防止上下文淹没
3. 错误信息对智能体友好（包含修复建议）
"""

from __future__ import annotations
from typing import Any, Callable, Optional
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import re


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    data: Any = None
    error: Optional[str] = None
    hint: Optional[str] = None  # 给智能体的修复建议
    
    def __str__(self) -> str:
        if self.success:
            return f"✅ {self.data}"
        return f"❌ {self.error}\n💡 Hint: {self.hint}"


class Tool(ABC):
    """工具基类 - 所有工具必须继承此类"""
    
    name: str
    description: str
    
    @abstractmethod
    def execute(self, *args, **kwargs) -> ToolResult:
        """执行工具"""
        pass
    
    @abstractmethod
    def validate_input(self, *args, **kwargs) -> tuple[bool, str]:
        """验证输入是否合法"""
        pass


class FileReadTool(Tool):
    """
    文件读取工具
    
    Harness 设计决策：
    - 限制最大行数，防止上下文淹没
    - 自动添加行号，方便智能体定位
    - 超出限制时给出精确的修复建议
    """
    
    name = "file_read"
    description = "读取文件内容，自动添加行号"
    
    def __init__(self, max_lines: int = 100):
        """
        Args:
            max_lines: 最大读取行数（Harness 约束）
        """
        self.max_lines = max_lines
    
    def validate_input(self, filepath: str, **kwargs) -> tuple[bool, str]:
        if not filepath:
            return False, "filepath is required"
        if not isinstance(filepath, str):
            return False, f"filepath must be string, got {type(filepath)}"
        return True, ""
    
    def execute(self, filepath: str, start_line: int = 1, 
                end_line: Optional[int] = None) -> ToolResult:
        """
        读取文件
        
        Args:
            filepath: 文件路径
            start_line: 起始行号（1-based）
            end_line: 结束行号（None 表示到文件末尾）
        
        Returns:
            ToolResult with file content with line numbers
        """
        # 验证输入
        valid, error = self.validate_input(filepath)
        if not valid:
            return ToolResult(
                success=False, 
                error=error,
                hint="Provide a valid filepath string"
            )
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # 计算实际范围
            total_lines = len(lines)
            actual_start = max(1, start_line) - 1  # 转 0-based
            
            if end_line is None:
                actual_end = min(total_lines, actual_start + self.max_lines)
            else:
                actual_end = min(end_line, actual_start + self.max_lines)
            
            # 检查是否被截断
            requested_lines = (end_line or total_lines) - start_line + 1
            truncated = requested_lines > self.max_lines
            
            # 构建输出（带行号）
            output_lines = []
            for i in range(actual_start, actual_end):
                output_lines.append(f"{i+1:4d} | {lines[i].rstrip()}")
            
            result = "\n".join(output_lines)
            
            if truncated:
                result += f"\n\n⚠️ Output truncated (max {self.max_lines} lines)"
                hint = f"Use start_line/end_line to read specific sections. " \
                       f"Total lines: {total_lines}"
                return ToolResult(success=True, data=result, hint=hint)
            
            return ToolResult(success=True, data=result)
            
        except FileNotFoundError:
            return ToolResult(
                success=False,
                error=f"File not found: {filepath}",
                hint="Check the filepath is correct. Use search_dir to find files."
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                hint="Try a different file or check permissions"
            )


class CodeSearchTool(Tool):
    """
    代码搜索工具
    
    Harness 设计决策：
    - 限制返回结果数量（SWE-agent 论文的关键发现！）
    - 超过限制时，要求智能体细化搜索，而不是返回一堆噪音
    - 这是"渐进式披露"模式的体现
    """
    
    name = "code_search"
    description = "在代码中搜索模式，返回匹配位置"
    
    def __init__(self, max_results: int = 50):
        """
        Args:
            max_results: 最大返回结果数（Harness 约束）
                        SWE-agent 论文证明：50 是"恰到好处"的数字
        """
        self.max_results = max_results
    
    def validate_input(self, pattern: str, **kwargs) -> tuple[bool, str]:
        if not pattern:
            return False, "pattern is required"
        if len(pattern) < 2:
            return False, "pattern too short, will match too many results"
        return True, ""
    
    def execute(self, pattern: str, directory: str = ".",
                file_pattern: str = "*.py") -> ToolResult:
        """
        搜索代码
        
        Args:
            pattern: 搜索模式（正则表达式）
            directory: 搜索目录
            file_pattern: 文件匹配模式
        
        Returns:
            ToolResult with list of matches (file:line:content)
        """
        valid, error = self.validate_input(pattern)
        if not valid:
            return ToolResult(
                success=False,
                error=error,
                hint="Provide a more specific search pattern"
            )
        
        try:
            import glob
            import os
            
            matches = []
            regex = re.compile(pattern)
            
            for filepath in glob.glob(
                os.path.join(directory, "**", file_pattern),
                recursive=True
            ):
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        for i, line in enumerate(f, 1):
                            if regex.search(line):
                                matches.append({
                                    "file": filepath,
                                    "line": i,
                                    "content": line.strip()[:80]  # 截断长行
                                })
                                
                                # 🔑 Harness 关键约束：限制结果数量
                                if len(matches) >= self.max_results:
                                    return ToolResult(
                                        success=True,
                                        data=matches,
                                        hint=f"Too many results (>{self.max_results}). "
                                             f"Refine your pattern: '{pattern}'"
                                    )
                except:
                    continue
            
            if not matches:
                return ToolResult(
                    success=True,
                    data=[],
                    hint=f"No matches for '{pattern}'. Try a broader search."
                )
            
            return ToolResult(success=True, data=matches)
            
        except re.error as e:
            return ToolResult(
                success=False,
                error=f"Invalid regex: {e}",
                hint="Check regex syntax. Use simple patterns first."
            )


class ToolRegistry:
    """
    工具注册表
    
    集中管理所有可用工具，提供统一的调用接口。
    这是 Harness 的"入口点"—— 智能体通过这里访问所有能力。
    """
    
    def __init__(self):
        self._tools: dict[str, Tool] = {}
    
    def register(self, tool: Tool) -> None:
        """注册工具"""
        self._tools[tool.name] = tool
    
    def get(self, name: str) -> Tool | None:
        """获取工具"""
        return self._tools.get(name)
    
    def list_tools(self) -> list[dict]:
        """列出所有可用工具（供智能体发现）"""
        return [
            {"name": t.name, "description": t.description}
            for t in self._tools.values()
        ]
    
    def execute(self, name: str, *args, **kwargs) -> ToolResult:
        """
        执行工具调用
        
        这是智能体调用工具的唯一入口。
        所有调用都经过统一的验证和错误处理。
        """
        tool = self.get(name)
        if not tool:
            return ToolResult(
                success=False,
                error=f"Unknown tool: {name}",
                hint=f"Available tools: {list(self._tools.keys())}"
            )
        return tool.execute(*args, **kwargs)


# 预配置的工具注册表（生产环境可直接使用）
def create_default_registry() -> ToolRegistry:
    """创建默认工具注册表"""
    registry = ToolRegistry()
    registry.register(FileReadTool(max_lines=100))
    registry.register(CodeSearchTool(max_results=50))
    return registry