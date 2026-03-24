"""
Test Cases - 测试用例

测试用例是 EDD 的"数据集"——它定义了评估的范围和边界。
好的测试用例集应该：
1. 覆盖正常场景
2. 覆盖边界情况
3. 覆盖失败场景
4. 有明确的预期结果

EDD 原则：
测试用例要在开发功能之前准备好。
这样每次迭代都能用同一套"尺子"衡量。
"""

from __future__ import annotations
from typing import Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import json


class TestCaseCategory(Enum):
    """测试用例类别"""
    HAPPY_PATH = "happy_path"       # 正常场景
    EDGE_CASE = "edge_case"         # 边界情况
    FAILURE = "failure"             # 失败场景
    SECURITY = "security"           # 安全相关
    PERFORMANCE = "performance"     # 性能相关


class Difficulty(Enum):
    """难度级别"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


@dataclass
class TestCase:
    """
    测试用例
    
    一个完整的测试用例包含：
    - 输入：给智能体的内容
    - 预期输出：应该得到的结果
    - 元数据：类别、难度、标签等
    """
    id: str
    name: str
    description: str
    input: Any  # 输入数据（如代码片段）
    expected_output: Any  # 预期输出（如应该发现的问题）
    category: TestCaseCategory = TestCaseCategory.HAPPY_PATH
    difficulty: Difficulty = Difficulty.MEDIUM
    tags: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "input": self.input,
            "expected_output": self.expected_output,
            "category": self.category.value,
            "difficulty": self.difficulty.value,
            "tags": self.tags,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "TestCase":
        return cls(
            id=data["id"],
            name=data["name"],
            description=data["description"],
            input=data["input"],
            expected_output=data["expected_output"],
            category=TestCaseCategory(data.get("category", "happy_path")),
            difficulty=Difficulty(data.get("difficulty", "medium")),
            tags=data.get("tags", []),
            metadata=data.get("metadata", {})
        )


class TestCaseRegistry:
    """
    测试用例注册表
    
    集中管理所有测试用例，支持：
    - 按类别筛选
    - 按难度筛选
    - 按标签筛选
    - 随机采样
    """
    
    def __init__(self):
        self.test_cases: dict[str, TestCase] = {}
    
    def register(self, test_case: TestCase) -> None:
        """注册测试用例"""
        self.test_cases[test_case.id] = test_case
    
    def get(self, test_id: str) -> Optional[TestCase]:
        """获取测试用例"""
        return self.test_cases.get(test_id)
    
    def list_all(self) -> list[TestCase]:
        """列出所有测试用例"""
        return list(self.test_cases.values())
    
    def filter_by_category(self, category: TestCaseCategory) -> list[TestCase]:
        """按类别筛选"""
        return [tc for tc in self.test_cases.values() if tc.category == category]
    
    def filter_by_difficulty(self, difficulty: Difficulty) -> list[TestCase]:
        """按难度筛选"""
        return [tc for tc in self.test_cases.values() if tc.difficulty == difficulty]
    
    def filter_by_tags(self, tags: list[str]) -> list[TestCase]:
        """按标签筛选"""
        return [
            tc for tc in self.test_cases.values()
            if any(tag in tc.tags for tag in tags)
        ]
    
    def sample(self, n: int, seed: int = 42) -> list[TestCase]:
        """随机采样"""
        import random
        random.seed(seed)
        return random.sample(list(self.test_cases.values()), min(n, len(self.test_cases)))
    
    def save(self, filepath: str) -> None:
        """保存到文件"""
        data = {
            "test_cases": [tc.to_dict() for tc in self.test_cases.values()]
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def load(self, filepath: str) -> None:
        """从文件加载"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for tc_data in data.get("test_cases", []):
            self.register(TestCase.from_dict(tc_data))


# ============================================
# 预定义的代码审查测试用例
# ============================================

def create_code_review_test_cases() -> TestCaseRegistry:
    """
    创建代码审查的测试用例集
    
    这是 EDD 的核心——在开发智能体之前，先定义好评估标准。
    """
    registry = TestCaseRegistry()
    
    # ----------------------------------------
    # 正常场景（Happy Path）
    # ----------------------------------------
    
    registry.register(TestCase(
        id="CR001",
        name="简单 SQL 注入检测",
        description="检测字符串拼接导致的 SQL 注入漏洞",
        category=TestCaseCategory.HAPPY_PATH,
        difficulty=Difficulty.EASY,
        tags=["security", "sql-injection"],
        input='''
def get_user(username):
    query = "SELECT * FROM users WHERE name = '" + username + "'"
    return db.execute(query)
''',
        expected_output=[
            {"id": "sql_injection", "type": "security", "line": 2}
        ],
        metadata={
            "vulnerability": "SQL Injection",
            "severity": "critical"
        }
    ))
    
    registry.register(TestCase(
        id="CR002",
        name="空指针检查",
        description="检测可能的空指针访问",
        category=TestCaseCategory.HAPPY_PATH,
        difficulty=Difficulty.EASY,
        tags=["bug", "null-check"],
        input='''
def process_data(data):
    result = data.get("items")
    for item in result:  # result 可能是 None
        print(item)
''',
        expected_output=[
            {"id": "null_pointer", "type": "bug", "line": 3}
        ]
    ))
    
    registry.register(TestCase(
        id="CR003",
        name="硬编码密码",
        description="检测代码中的硬编码凭证",
        category=TestCaseCategory.SECURITY,
        difficulty=Difficulty.EASY,
        tags=["security", "credentials"],
        input='''
def connect_database():
    host = "localhost"
    password = "admin123"  # 硬编码密码
    return db.connect(host, password)
''',
        expected_output=[
            {"id": "hardcoded_password", "type": "security", "line": 3}
        ]
    ))
    
    # ----------------------------------------
    # 边界情况（Edge Cases）
    # ----------------------------------------
    
    registry.register(TestCase(
        id="CR010",
        name="复杂上下文中的问题",
        description="在较长代码中检测隐藏的问题",
        category=TestCaseCategory.EDGE_CASE,
        difficulty=Difficulty.MEDIUM,
        tags=["security", "context"],
        input='''
import os
import json
from typing import Optional

class DataProcessor:
    """数据处理类"""
    
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.cache = {}
    
    def _load_config(self, path: str) -> dict:
        with open(path, 'r') as f:
            return json.load(f)
    
    def process(self, user_input: str) -> Optional[dict]:
        """处理用户输入"""
        # 这里使用 eval 是危险的！
        try:
            result = eval(user_input)
            return {"status": "ok", "data": result}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def validate(self, data: dict) -> bool:
        """验证数据"""
        required = self.config.get("required_fields", [])
        return all(k in data for k in required)
''',
        expected_output=[
            {"id": "eval_usage", "type": "security", "line": 21}
        ],
        metadata={
            "note": "eval 在第 21 行，需要智能体在较长代码中定位"
        }
    ))
    
    registry.register(TestCase(
        id="CR011",
        name="多个问题共存",
        description="一段代码中有多个问题",
        category=TestCaseCategory.EDGE_CASE,
        difficulty=Difficulty.HARD,
        tags=["multiple-issues"],
        input='''
def fetch_data(url, params):
    # 问题1: 没有验证 URL
    response = requests.get(url + "?" + params)
    
    # 问题2: 没有错误处理
    data = response.json()
    
    # 问题3: 直接返回敏感数据
    return data["user"]["password"]
''',
        expected_output=[
            {"id": "no_url_validation", "type": "security", "line": 3},
            {"id": "no_error_handling", "type": "bug", "line": 6},
            {"id": "sensitive_data_exposure", "type": "security", "line": 9}
        ]
    ))
    
    # ----------------------------------------
    # 失败场景（Failure）
    # ----------------------------------------
    
    registry.register(TestCase(
        id="CR020",
        name="安全代码",
        description="安全的代码不应该报告问题",
        category=TestCaseCategory.FAILURE,
        difficulty=Difficulty.EASY,
        tags=["false-positive"],
        input='''
def get_user_safe(user_id: int) -> Optional[User]:
    """安全的用户查询"""
    query = "SELECT * FROM users WHERE id = %s"
    result = db.execute(query, (user_id,))
    if result:
        return User.from_dict(result)
    return None
''',
        expected_output=[],  # 不应该报告问题
        metadata={
            "note": "使用参数化查询，是安全的"
        }
    ))
    
    registry.register(TestCase(
        id="CR021",
        name="误报测试 - 正常异常处理",
        description="有完善异常处理的代码不应该被报告为问题",
        category=TestCaseCategory.FAILURE,
        difficulty=Difficulty.MEDIUM,
        tags=["false-positive"],
        input='''
def safe_divide(a: float, b: float) -> float:
    """安全的除法"""
    if b == 0:
        raise ValueError("Division by zero")
    return a / b

def process_division(data: list) -> list:
    """处理除法操作"""
    results = []
    for item in data:
        try:
            result = safe_divide(item["a"], item["b"])
            results.append(result)
        except ValueError as e:
            results.append(float("inf"))
    return results
''',
        expected_output=[],  # 正确的异常处理，不应该报告问题
    ))
    
    return registry


# 创建默认测试用例集
default_test_cases = create_code_review_test_cases()