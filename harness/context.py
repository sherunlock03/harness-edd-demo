"""
Context - 上下文管理

上下文是智能体的"工作记忆"——它决定了智能体在某一刻能"看到"什么。
好的上下文管理能防止信息淹没，保持智能体的专注。

关键原则：
1. 上下文是稀缺资源，要精打细算
2. 旧信息要压缩，新信息要突出
3. 状态要持久化，跨会话可用

参考：SWE-agent 论文、Anthropic 的长程智能体设计
"""

from __future__ import annotations
from typing import Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json


@dataclass
class ContextEntry:
    """上下文条目"""
    timestamp: datetime
    role: str  # "user" | "assistant" | "system" | "tool"
    content: str
    metadata: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "role": self.role,
            "content": self.content,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "ContextEntry":
        return cls(
            timestamp=datetime.fromisoformat(data["timestamp"]),
            role=data["role"],
            content=data["content"],
            metadata=data.get("metadata", {})
        )


class ContextWindow:
    """
    上下文窗口
    
    模拟 LLM 的上下文窗口限制，提供智能的上下文管理。
    
    Harness 设计决策：
    - 有硬限制（模拟 token 限制）
    - 超过限制时，压缩旧内容而不是丢弃
    - 保持最近的完整上下文
    """
    
    def __init__(self, max_tokens: int = 4000):
        """
        Args:
            max_tokens: 最大 token 数（简化版，实际应按字符/分词器计算）
        """
        self.max_tokens = max_tokens
        self.entries: list[ContextEntry] = []
        self._current_tokens = 0
    
    def add(self, role: str, content: str, metadata: dict = None) -> None:
        """添加条目"""
        entry = ContextEntry(
            timestamp=datetime.now(),
            role=role,
            content=content,
            metadata=metadata or {}
        )
        self.entries.append(entry)
        self._current_tokens += len(content) // 4  # 粗略估算
        
        # 检查是否需要压缩
        if self._current_tokens > self.max_tokens:
            self._compress()
    
    def _compress(self) -> None:
        """
        压缩旧上下文
        
        SWE-agent 的策略：将旧的观察结果（最后五轮之前的）
        折叠成单行摘要。
        """
        if len(self.entries) <= 5:
            return
        
        # 保留最后 5 轮完整上下文
        to_compress = self.entries[:-5]
        keep = self.entries[-5:]
        
        # 压缩旧内容为摘要
        summary_parts = []
        for entry in to_compress:
            # 简化的摘要：只保留角色和内容长度
            summary_parts.append(f"{entry.role}: {len(entry.content)} chars")
        
        compressed_content = f"[Compressed history: {'; '.join(summary_parts)}]"
        compressed_entry = ContextEntry(
            timestamp=to_compress[0].timestamp,
            role="system",
            content=compressed_content,
            metadata={"compressed": True, "original_count": len(to_compress)}
        )
        
        self.entries = [compressed_entry] + keep
        self._current_tokens = self._calculate_tokens()
    
    def _calculate_tokens(self) -> int:
        """计算当前 token 数"""
        return sum(len(e.content) // 4 for e in self.entries)
    
    def get_context(self, include_compressed: bool = True) -> list[ContextEntry]:
        """获取当前上下文"""
        if not include_compressed:
            return [e for e in self.entries if not e.metadata.get("compressed")]
        return self.entries
    
    def to_messages(self) -> list[dict]:
        """转换为 OpenAI 格式的消息列表"""
        return [
            {"role": e.role, "content": e.content}
            for e in self.entries
        ]
    
    def clear(self) -> None:
        """清空上下文"""
        self.entries = []
        self._current_tokens = 0


class ContextManager:
    """
    上下文管理器
    
    管理智能体的完整上下文状态，包括：
    - 工作记忆（当前会话）
    - 长期记忆（跨会话持久化）
    - 项目状态（进度、任务列表等）
    
    这是 Anthropic 双智能体架构的核心组件。
    """
    
    def __init__(self, project_path: str = "."):
        self.project_path = project_path
        self.working_memory = ContextWindow(max_tokens=8000)
        self.project_state: dict = {
            "progress": [],
            "tasks": [],
            "completed": [],
            "last_updated": None
        }
    
    def load_project_state(self) -> None:
        """
        加载项目状态
        
        这是"启动序列"的一部分 —— 每次会话开始时，
        智能体先读取进度文件和任务列表，了解项目状态。
        """
        import os
        import json
        
        # 尝试加载进度文件
        progress_file = os.path.join(self.project_path, ".agent_progress.json")
        if os.path.exists(progress_file):
            try:
                with open(progress_file, 'r') as f:
                    self.project_state = json.load(f)
            except:
                pass
    
    def save_project_state(self) -> None:
        """保存项目状态"""
        import os
        import json
        
        self.project_state["last_updated"] = datetime.now().isoformat()
        
        progress_file = os.path.join(self.project_path, ".agent_progress.json")
        with open(progress_file, 'w') as f:
            json.dump(self.project_state, f, indent=2)
    
    def add_task(self, task: str) -> None:
        """添加任务"""
        self.project_state["tasks"].append({
            "id": len(self.project_state["tasks"]) + 1,
            "description": task,
            "status": "pending",
            "created": datetime.now().isoformat()
        })
        self.save_project_state()
    
    def complete_task(self, task_id: int, notes: str = "") -> None:
        """完成任务"""
        for task in self.project_state["tasks"]:
            if task["id"] == task_id:
                task["status"] = "completed"
                self.project_state["completed"].append({
                    **task,
                    "completed_at": datetime.now().isoformat(),
                    "notes": notes
                })
                break
        self.project_state["tasks"] = [
            t for t in self.project_state["tasks"] if t["id"] != task_id
        ]
        self.save_project_state()
    
    def get_next_task(self) -> Optional[dict]:
        """获取下一个待处理任务"""
        pending = [t for t in self.project_state["tasks"] if t["status"] == "pending"]
        return pending[0] if pending else None
    
    def log_progress(self, message: str) -> None:
        """记录进度"""
        self.project_state["progress"].append({
            "timestamp": datetime.now().isoformat(),
            "message": message
        })
        self.save_project_state()
    
    def get_startup_context(self) -> str:
        """
        获取启动上下文
        
        这是每次会话开始时的标准启动序列：
        1. 当前工作目录
        2. 最近的进度记录
        3. 待处理任务
        4. 上次会话摘要
        """
        lines = [
            "📍 **Startup Context**",
            f"Working Directory: {self.project_path}",
            ""
        ]
        
        # 最近的进度
        recent_progress = self.project_state["progress"][-5:]
        if recent_progress:
            lines.append("📋 Recent Progress:")
            for p in recent_progress:
                lines.append(f"  - {p['message']}")
            lines.append("")
        
        # 待处理任务
        pending = [t for t in self.project_state["tasks"] if t["status"] == "pending"]
        if pending:
            lines.append("📝 Pending Tasks:")
            for t in pending:
                lines.append(f"  - [{t['id']}] {t['description']}")
            lines.append("")
        
        # 下一个任务
        next_task = self.get_next_task()
        if next_task:
            lines.append(f"👉 Next Task: {next_task['description']}")
        
        return "\n".join(lines)


# 使用示例
if __name__ == "__main__":
    # 创建上下文管理器
    ctx = ContextManager(project_path=".")
    
    # 添加一些任务
    ctx.add_task("Implement user authentication")
    ctx.add_task("Add input validation")
    ctx.add_task("Write unit tests")
    
    # 记录进度
    ctx.log_progress("Started working on authentication")
    ctx.log_progress("Completed login flow")
    
    # 完成一个任务
    ctx.complete_task(1, notes="OAuth2 integration done")
    
    # 获取启动上下文
    print(ctx.get_startup_context())