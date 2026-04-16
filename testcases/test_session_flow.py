from __future__ import annotations

import json

import allure
import pytest
from requests.exceptions import RequestException

from common.assertions import ResponseAssertor
from common.models import LoginCase
from common.result_recorder import result_recorder
from common.yaml_loader import YamlDataLoader


# 在模块加载时读取 session/cookie 演示用例。
loader = YamlDataLoader()
SESSION_CASES = loader.load_cases("session_cases.yaml")


@allure.feature("Cookie Session Flow")
@pytest.mark.parametrize(
    "case", SESSION_CASES, ids=[case.case_id for case in SESSION_CASES]
)
def test_cookie_session_flow(case: LoginCase, api_client) -> None:
    # 设置 Allure 展示信息。
    allure.dynamic.title(case.title)
    allure.dynamic.tag(*case.tags)

    try:
        # 第一步：请求 set-cookie 接口。
        response = api_client.send(case.request)
    except RequestException as exc:
        pytest.skip(f"External demo API is unreachable in current environment: {exc}")

    # 第二步：断言 set-cookie 的结果。
    assert_result = ResponseAssertor.assert_case(response, case.expected)
    #     AssertResult(
    #     passed=True,
    #     details=[
    #         "status_code=302",
    #         "cookies_present=True"
    #             ]
    # )
    final_result = assert_result
    error_message = ""
    _attach_case_artifacts(case, response)

    # 第三步：用同一个 Session 调 follow_up，验证 cookie 仍然存在。
    if case.follow_up and assert_result.passed:
        with allure.step(case.follow_up["title"]):
            try:
                follow_response = api_client.send(case.follow_up)
            except RequestException as exc:
                pytest.skip(
                    f"Follow-up demo API is unreachable in current environment: {exc}"
                )
            allure.attach(
                json.dumps(follow_response.body, ensure_ascii=False, indent=2),
                name="follow_up_response",
                attachment_type=allure.attachment_type.JSON,
            )
            follow_assert = ResponseAssertor.assert_case(
                follow_response, case.follow_up["expected"]
            )
            if not follow_assert.passed:
                final_result = follow_assert
                error_message = follow_assert.message

    # 第四步：把执行明细写入数据库。
    result_recorder.record_case(case, response, final_result, error_message)
    assert final_result.passed, final_result.message


def _attach_case_artifacts(case: LoginCase, response) -> None:
    # 记录当前请求配置。
    allure.attach(
        json.dumps(case.request, ensure_ascii=False, indent=2),
        name="request",
        attachment_type=allure.attachment_type.JSON,
    )
    # 记录主响应内容。
    allure.attach(
        (
            json.dumps(response.body, ensure_ascii=False, indent=2)
            if isinstance(response.body, (dict, list))
            else response.text
        ),
        name="response",
        attachment_type=(
            allure.attachment_type.JSON
            if isinstance(response.body, (dict, list))
            else allure.attachment_type.TEXT
        ),
    )
