"""
Format - 结构化输出格式

格式是 Harness 的"语言"——它决定了智能体如何理解输出。
好的格式设计能让智能体更准确地处理信息，减少歧义。

关键原则：
1. 输出结构化，便于智能体解析
2. 信息分层，重要的在前
3. 包含元信息，帮助智能体做决策
"""

from __future__ import annotations
from typing import Optional
from dataclasses import dataclass, field, asdict
from enum import Enum
import json


class Severity(Enum):
    """问题严重程度"""
    CRITICAL = "critical"    # 必须修复
    WARNING = "warning"      # 建议修复
    INFO = "info"           # 信息提示
    STYLE = "style"         # 代码风格


class FindingType(Enum):
    """发现类型"""
    BUG = "bug"             # 潜在 Bug
    SECURITY = "security"   # 安全问题
    PERFORMANCE = "performance"  # 性能问题
    STYLE = "style"         # 代码风格
    BEST_PRACTICE = "best_practice"  # 最佳实践


@dataclass
class Finding:
    """
    单个审查发现
    
    结构化的发现报告，包含所有智能体需要的信息。
    """
    type: FindingType
    severity: Severity
    line: int
    message: str
    suggestion: str  # 可操作的建议
    code_snippet: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            "type": self.type.value,
            "severity": self.severity.value,
            "line": self.line,
            "message": self.message,
            "suggestion": self.suggestion,
            "code_snippet": self.code_snippet
        }
    
    def __str__(self) -> str:
        severity_icons = {
            Severity.CRITICAL: "🔴",
            Severity.WARNING: "🟡",
            Severity.INFO: "🔵",
            Severity.STYLE: "⚪"
        }
        icon = severity_icons.get(self.severity, "⚪")
        return f"{icon} Line {self.line}: {self.message}\n   💡 {self.suggestion}"


@dataclass
class CodeReviewResult:
    """
    代码审查结果
    
    这是结构化输出的核心 —— 所有审查结果都遵循这个格式。
    智能体可以可靠地解析和处理这个结构。
    
    Harness 设计决策：
    - 用 JSON 格式，防止智能体随意修改（Anthropic 的经验）
    - 分层组织信息：摘要 → 发现 → 建议
    - 包含评估元数据
    """
    file_path: str
    summary: str
    findings: list[Finding] = field(default_factory=list)
    overall_score: float = 0.0  # 0-100
    passed: bool = False
    
    def add_finding(self, finding: Finding) -> None:
        """添加发现"""
        self.findings.append(finding)
        self._update_score()
    
    def _update_score(self) -> None:
        """根据发现更新分数"""
        if not self.findings:
            self.overall_score = 100.0
            self.passed = True
            return
        
        # 根据严重程度扣分
        penalties = {
            Severity.CRITICAL: 25,
            Severity.WARNING: 10,
            Severity.INFO: 5,
            Severity.STYLE: 2
        }
        
        total_penalty = sum(
            penalties.get(f.severity, 0) for f in self.findings
        )
        self.overall_score = max(0, 100 - total_penalty)
        self.passed = self.overall_score >= 60
    
    def to_json(self) -> str:
        """导出为 JSON"""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)
    
    def to_dict(self) -> dict:
        """转为字典"""
        return {
            "file_path": self.file_path,
            "summary": self.summary,
            "findings": [f.to_dict() for f in self.findings],
            "overall_score": self.overall_score,
            "passed": self.passed
        }
    
    def __str__(self) -> str:
        """人类可读格式"""
        lines = [
            f"📄 Code Review: {self.file_path}",
            f"{'='*50}",
            f"Summary: {self.summary}",
            f"Score: {self.overall_score:.0f}/100 {'✅ PASS' if self.passed else '❌ FAIL'}",
            f"",
            f"Findings ({len(self.findings)}):"
        ]
        
        if self.findings:
            for f in self.findings:
                lines.append(f"  {f}")
        else:
            lines.append("  No issues found! 🎉")
        
        return "\n".join(lines)


class StructuredOutput:
    """
    结构化输出解析器
    
    将 LLM 的原始输出解析为结构化格式。
    这是 Harness 的"翻译层"——让智能体的输出变得可预测。
    """
    
    @staticmethod
    def parse_review_output(raw_output: str, file_path: str) -> CodeReviewResult:
        """
        解析 LLM 的审查输出
        
        这是一个简化的解析器，实际项目中可能需要更复杂的逻辑。
        """
        result = CodeReviewResult(
            file_path=file_path,
            summary="Parsed from LLM output"
        )
        
        # 简单的关键词检测（实际项目中会用更复杂的解析）
        lines = raw_output.split('\n')
        
        for i, line in enumerate(lines, 1):
            line_lower = line.lower()
            
            # 检测安全问题
            if any(kw in line_lower for kw in ['sql injection', 'xss', 'hardcoded password']):
                result.add_finding(Finding(
                    type=FindingType.SECURITY,
                    severity=Severity.CRITICAL,
                    line=i,
                    message="Potential security vulnerability detected",
                    suggestion="Review and sanitize user input"
                ))
            
            # 检测性能问题
            elif any(kw in line_lower for kw in ['n+1', 'slow query', 'inefficient']):
                result.add_finding(Finding(
                    type=FindingType.PERFORMANCE,
                    severity=Severity.WARNING,
                    line=i,
                    message="Potential performance issue",
                    suggestion="Consider optimizing this code path"
                ))
            
            # 检测潜在 Bug
            elif any(kw in line_lower for kw in ['bug', 'error', 'crash', 'null']):
                result.add_finding(Finding(
                    type=FindingType.BUG,
                    severity=Severity.WARNING,
                    line=i,
                    message="Potential bug detected",
                    suggestion="Add null checks and error handling"
                ))
        
        # 如果没有发现，设置一个高分
        if not result.findings:
            result.overall_score = 95.0
            result.passed = True
            result.summary = "No significant issues found in code review"
        
        return result


# 格式化模板（供 LLM 使用）
REVIEW_OUTPUT_TEMPLATE = """
Please output your code review in the following JSON format:

```json
{
  "summary": "Brief summary of the review",
  "findings": [
    {
      "type": "bug|security|performance|style|best_practice",
      "severity": "critical|warning|info|style",
      "line": <line_number>,
      "message": "Description of the issue",
      "suggestion": "Actionable suggestion to fix"
    }
  ],
  "overall_score": <0-100>
}
```
"""