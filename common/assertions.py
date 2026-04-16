from __future__ import annotations

from typing import Any

from common.models import ApiResponse, AssertResult


class ResponseAssertor:
    @staticmethod
    def assert_case(response: ApiResponse, expected: dict[str, Any]) -> AssertResult:
        # details 记录成功项和失败项，方便最后拼成一条可读消息。
        details: list[str] = []
        failures: list[str] = []

        # 第一层：检查状态码。
        expected_status = expected.get("status_code")
        if expected_status is not None:
            if response.status_code == expected_status:
                details.append(f"status_code={expected_status}")
            else:
                failures.append(
                    f"Expected status_code={expected_status}, actual={response.status_code}"
                )

        # 第二层：检查是否产生了 cookie。
        if "cookies_present" in expected:
            # login_cases.yaml 中的 expected.cookies_present 是false（布尔值），
            # response.cookies 是字典结构
            # bool(response.cookies)空字典转化为false，字典有内容转化为true
            cookie_present = bool(response.cookies)
            if cookie_present == bool(expected["cookies_present"]):
                details.append(f"cookies_present={cookie_present}")
            else:
                failures.append(
                    f"Expected cookies_present={expected['cookies_present']}, actual={cookie_present}"
                )

        # 第三层：逐条执行 body_rules 中定义的字段断言。
        for rule in expected.get(
            "body_rules", []
        ):  # get寻找"body_rules"，如果没有返回[]，保证后续循环不会报错
            success, message = ResponseAssertor._check_rule(response.body, rule)
            if success:
                details.append(message)
            else:
                failures.append(message)
        # “只要失败列表为空，就说明整条用例断言通过；只要有任意失败项，就说明断言失败。”
        passed = not failures
        if failures:
            details.extend(failures)
        return AssertResult(passed=passed, details=details)

    @staticmethod
    def _check_rule(body: Any, rule: dict[str, Any]) -> tuple[bool, str]:
        # path 表示字段路径，例如 data.id；op 表示断言方式。
        # path 决定“检查谁”
        # op 决定“怎么检查”
        path = rule["path"]
        op = rule.get("op", "eq")
        expected = rule.get("expected")
        actual = ResponseAssertor._extract(body, path)
        # 举个例子,传入的类似：({"token": "QpwL5tke4Pnpja7X4"},"token")
        # actual = ResponseAssertor._extract(body, path)这句，就是取到响应结果里面，path需要的变量的值，
        # 这里就是QpwL5tke4Pnpja7X4（token的值）
        if op == "eq":
            success = actual == expected
            return success, f"{path} == {expected!r} (actual={actual!r})"
        if op == "contains":
            success = actual is not None and expected in actual
            return success, f"{path} contains {expected!r} (actual={actual!r})"
        if op == "exists":
            success = actual is not None
            # 例如： path = "token"，actual = "abc123"
            # f"{path} exists (actual={actual!r})结果就是："token exists (actual='abc123')"
            return (
                success,
                f"{path} exists (actual={actual!r})",
            )  # 这里的 !r 表示：用 Python 的 repr() 形式显示这个值。
            # {actual可能是字符串，就会加上引号；可能是数字，就直接显示；可能是 None，就显示 None}
        if op == "not_empty":
            success = actual not in (None, "", [], {})
            return success, f"{path} not_empty (actual={actual!r})"
        raise ValueError(f"Unsupported assert op: {op}")

    @staticmethod
    def _extract(body: Any, path: str) -> Any:
        # 按 a.b.c 的形式从响应体中逐层取值。
        # 如果中途任何一层不存在，就返回 None，让断言自然失败。
        current = body
        # 举例，login001里expected里有个body_rules，path是data.id，
        # .split(".")后是["data","id"]，先从body里取data，再从data里取id，最后返回这个值
        for part in path.split("."):
            if isinstance(current, dict):
                current = current.get(part)
            # 如果 path 是 data.0.name，它还可以继续按列表下标往下取
            elif isinstance(current, list) and part.isdigit():
                index = int(part)
                current = current[index] if 0 <= index < len(current) else None
            else:
                return None
        return current
