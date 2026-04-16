from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# LoginCase 表示一条“完整测试用例”。
# 这里不关心它来自哪个 yaml 文件，只关心运行时需要哪些字段。
@dataclass(slots=True)
class LoginCase:
    case_id: str
    title: str
    api_name: str
    enabled: bool
    tags: list[str]
    request: dict[str, Any]
    expected: dict[str, Any]
    # follow_up 用来描述“登录后继续请求另一个接口”的场景，没有时为 None。
    follow_up: dict[str, Any] | None = None


# ApiResponse 是统一的响应对象。
# 这样测试层就不用直接操作 requests 原始 Response，读起来更清楚。
@dataclass(slots=True)
class ApiResponse:
    status_code: int
    headers: dict[str, Any]
    cookies: dict[str, str]
    body: Any
    text: str
    elapsed_ms: int
    request_url: str
    request_method: str
    request_payload: dict[str, Any]

    @property
    def is_json(self) -> bool:
        # body 如果是 dict 或 list，说明本次响应已被成功解析为 JSON。
        return isinstance(self.body, (dict, list))


# AssertResult 用来统一表达“断言是否通过”和“失败原因是什么”。
@dataclass(slots=True)
class AssertResult:
    passed: bool
    details: list[str] = field(default_factory=list)

    @property
    def message(self) -> str:
        # 把多条断言信息拼接成一条可直接展示的错误消息。
        return " | ".join(self.details)
