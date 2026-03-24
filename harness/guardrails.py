"""
Guardrails - 护栏机制

护栏是 Harness 的"安全网"——它防止错误级联传播，在问题恶化前拦截。

关键原则：
1. 失败是常态，要有容错设计
2. 错误信息要包含修复建议
3. 有明确的降级策略
"""

from __future__ import annotations
from typing import Callable, Any, TypeVar, Optional
from dataclasses import dataclass
from functools import wraps
import time
import threading

T = TypeVar('T')


@dataclass
class GuardrailError(Exception):
    """护栏错误"""
    message: str
    hint: str  # 给智能体的修复建议
    
    def __str__(self) -> str:
        return f"{self.message}\n💡 Hint: {self.hint}"


class Guardrail:
    """
    护栏基类
    
    所有护栏都继承此类，提供统一的错误处理接口。
    """
    
    def __init__(self, name: str):
        self.name = name
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        return False  # 不抑制异常
    
    def wrap(self, func: Callable[..., T]) -> Callable[..., T]:
        """包装函数，添加护栏保护"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            with self:
                return func(*args, **kwargs)
        return wrapper


class TimeoutGuard(Guardrail):
    """
    超时护栏
    
    防止智能体陷入无限等待。
    当操作超时时，给出明确的提示。
    """
    
    def __init__(self, timeout_seconds: float):
        super().__init__("timeout")
        self.timeout = timeout_seconds
        self._timer: Optional[threading.Timer] = None
    
    def __enter__(self):
        self._start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._timer:
            self._timer.cancel()
        return False
    
    def check(self) -> None:
        """检查是否超时"""
        elapsed = time.time() - self._start_time
        if elapsed > self.timeout:
            raise GuardrailError(
                message=f"Operation timed out after {self.timeout}s",
                hint="Consider breaking the task into smaller steps, "
                     "or increase the timeout limit"
            )
    
    def wrap(self, func: Callable[..., T]) -> Callable[..., T]:
        """包装函数，添加超时保护"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = None
            exception = None
            
            def target():
                nonlocal result, exception
                try:
                    result = func(*args, **kwargs)
                except Exception as e:
                    exception = e
            
            thread = threading.Thread(target=target)
            thread.start()
            thread.join(timeout=self.timeout)
            
            if thread.is_alive():
                raise GuardrailError(
                    message=f"Function '{func.__name__}' timed out after {self.timeout}s",
                    hint="The operation is taking too long. "
                         "Try with smaller input or increase timeout"
                )
            
            if exception:
                raise exception
            
            return result
        
        return wrapper


class RetryGuard(Guardrail):
    """
    重试护栏
    
    当操作失败时自动重试，但不会无限重试。
    每次重试之间有退避间隔。
    """
    
    def __init__(self, max_attempts: int = 3, 
                 backoff_seconds: float = 1.0,
                 exponential_backoff: bool = True):
        super().__init__("retry")
        self.max_attempts = max_attempts
        self.backoff_seconds = backoff_seconds
        self.exponential_backoff = exponential_backoff
    
    def wrap(self, func: Callable[..., T]) -> Callable[..., T]:
        """包装函数，添加重试保护"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(self.max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    
                    if attempt < self.max_attempts - 1:
                        # 计算退避时间
                        if self.exponential_backoff:
                            wait_time = self.backoff_seconds * (2 ** attempt)
                        else:
                            wait_time = self.backoff_seconds
                        
                        time.sleep(wait_time)
            
            # 所有重试都失败了
            raise GuardrailError(
                message=f"Function '{func.__name__}' failed after {self.max_attempts} attempts. "
                       f"Last error: {last_exception}",
                hint="The operation keeps failing. Check if the input is valid, "
                     "or if there's an issue with the underlying service"
            )
        
        return wrapper


class ValidationGuard(Guardrail):
    """
    验证护栏
    
    在操作执行前后验证数据，防止无效数据传播。
    """
    
    def __init__(self, 
                 pre_validate: Optional[Callable[[Any], bool]] = None,
                 post_validate: Optional[Callable[[Any], bool]] = None):
        super().__init__("validation")
        self.pre_validate = pre_validate
        self.post_validate = post_validate
    
    def wrap(self, func: Callable[..., T]) -> Callable[..., T]:
        """包装函数，添加验证保护"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 前置验证
            if self.pre_validate:
                for arg in args:
                    if not self.pre_validate(arg):
                        raise GuardrailError(
                            message=f"Pre-validation failed for argument: {arg}",
                            hint="Check the input format and constraints"
                        )
            
            # 执行函数
            result = func(*args, **kwargs)
            
            # 后置验证
            if self.post_validate:
                if not self.post_validate(result):
                    raise GuardrailError(
                        message=f"Post-validation failed for result: {result}",
                        hint="The output doesn't meet expected criteria. "
                             "This might indicate an issue with the function logic"
                    )
            
            return result
        
        return wrapper


class CompositeGuard(Guardrail):
    """
    组合护栏
    
    将多个护栏组合在一起，形成完整的保护链。
    """
    
    def __init__(self, guards: list[Guardrail]):
        super().__init__("composite")
        self.guards = guards
    
    def wrap(self, func: Callable[..., T]) -> Callable[..., T]:
        """包装函数，应用所有护栏"""
        wrapped = func
        for guard in reversed(self.guards):  # 从内到外包装
            wrapped = guard.wrap(wrapped)
        return wrapped


# 预配置的护栏组合（生产环境可用）
def create_default_guardrails() -> CompositeGuard:
    """创建默认护栏组合"""
    return CompositeGuard([
        TimeoutGuard(timeout_seconds=30),
        RetryGuard(max_attempts=3, backoff_seconds=1.0),
    ])


# 使用示例
if __name__ == "__main__":
    # 示例：带护栏的 API 调用
    @TimeoutGuard(5).wrap
    @RetryGuard(max_attempts=3).wrap
    def call_api(data: str) -> dict:
        """模拟一个可能失败的 API 调用"""
        import random
        if random.random() < 0.5:  # 50% 失败率
            raise ConnectionError("API temporarily unavailable")
        return {"status": "ok", "data": data}
    
    try:
        result = call_api("test")
        print(f"✅ Success: {result}")
    except GuardrailError as e:
        print(f"❌ Failed: {e}")