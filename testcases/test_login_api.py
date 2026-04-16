from __future__ import annotations

import json

import allure
import pytest
from requests.exceptions import RequestException

from common.assertions import ResponseAssertor
from common.models import LoginCase
from common.result_recorder import result_recorder
from common.yaml_loader import YamlDataLoader


# 在模块加载时读取登录相关的 yaml 用例。
# 实例化YamlDataLoader()类，没有传参，使用YamlDataLoader()类中默认的地址
loader = YamlDataLoader()
# 传入"login_cases.yaml",LOGIN_CASES拿到的filepath地址是：E:\pycharmlearn\login\data\login_cases.yaml
LOGIN_CASES = loader.load_cases("login_cases.yaml")
# 拿到了存了三个LoginCase对象的列表对象LOGIN_CASES的列表


@allure.feature("Public Login API")
@pytest.mark.parametrize(
    "case", LOGIN_CASES, ids=[case.case_id for case in LOGIN_CASES]
)
def test_public_login_api(case: LoginCase, api_client) -> None:
    # 设置 Allure 用例标题和标签，让报告更易读。
    allure.dynamic.title(case.title)
    allure.dynamic.tag(*case.tags)

    # 如果未配置 key，就直接跳过登录套件，避免出现误导性的失败。
    # 从 case.request 里取出 headers，再从 headers 里取出 x-api-key，拿到的值去掉首尾空白后赋给 api_key
    api_key = (case.request.get("headers", {}) or {}).get("x-api-key", "").strip()
    # 等价于：
    # headers = case.request.get("headers", {}) or {}
    # api_key = headers.get("x-api-key", "").strip()
    if not api_key:
        pytest.skip(
            "ReqRes API key is not configured. Update x-api-key in data/login_cases.yaml."
        )

    try:
        # 第一步：执行主请求。
        # 使用 api_client，按照当前测试用例定义好的 request 配置去发请求，并把响应结果保存到 response。
        response = api_client.send(case.request)
    except RequestException as exc:
        # 外网不可用时，不让示例项目失败，而是明确标记为 skip。
        pytest.skip(f"External demo API is unreachable in current environment: {exc}")

    # 如果服务端是因为 key 无效而返回 401，也跳过并提示配置问题。
    _skip_if_auth_blocked(response)
    # 第二步：对主请求结果做断言。
    # 传入响应结果，和这条用例里的expected配置，拿到断言结果assert_result
    assert_result = ResponseAssertor.assert_case(response, case.expected)
    # 上面这句执行login001成功后会返回一个AssertResult对象
    # AssertResult(
    #     passed=True,
    #     details=[
    #         "status_code=200",
    #         "cookies_present=False",
    #         "token exists (actual='QpwL5tke4Pnpja7X4')"
    #     ]
    # )
    # 先给后面流程准备变量
    final_result = assert_result
    error_message = ""

    # 无论成功失败，都把请求配置和响应内容挂到 Allure，便于复盘。
    # allure页面看到的request和response，就是通过_attach_case_artifacts()函数把内容写入 Allure 报告的。
    _attach_case_artifacts(case, response)

    # 第三步：如果定义了后续链路，并且主请求已通过，则继续执行 follow_up。
    if case.follow_up and assert_result.passed:
        with allure.step(case.follow_up["title"]):
            try:
                follow_response = api_client.send(case.follow_up)
            except RequestException as exc:
                pytest.skip(
                    f"Follow-up demo API is unreachable in current environment: {exc}"
                )
            _skip_if_auth_blocked(follow_response)
            follow_assert = ResponseAssertor.assert_case(
                follow_response, case.follow_up["expected"]
            )
            _attach_follow_up_artifacts(follow_response)
            if not follow_assert.passed:
                final_result = follow_assert
                error_message = follow_assert.message

    # 第四步：把本条用例结果写入 MySQL。
    result_recorder.record_case(case, response, final_result, error_message)
    # 第五步：真正交给 pytest 判断通过或失败。
    assert final_result.passed, final_result.message


def _attach_case_artifacts(case: LoginCase, response) -> None:
    # 把当前用例的请求配置写入 Allure 报告。
    allure.attach(
        json.dumps(case.request, ensure_ascii=False, indent=2),
        name="request",
        attachment_type=allure.attachment_type.JSON,
    )
    # 把主请求响应写入 Allure 报告。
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


def _attach_follow_up_artifacts(response) -> None:
    # 把后续链路请求的响应也写入 Allure 报告。
    allure.attach(
        (
            json.dumps(response.body, ensure_ascii=False, indent=2)
            if isinstance(response.body, (dict, list))
            else response.text
        ),
        name="follow_up_response",
        attachment_type=(
            allure.attachment_type.JSON
            if isinstance(response.body, (dict, list))
            else allure.attachment_type.TEXT
        ),
    )


def _skip_if_auth_blocked(response) -> None:
    # 如果 401 的原因是 key 无效，就不要继续断言业务逻辑了。
    if response.status_code != 401 or not isinstance(response.body, dict):
        return

    error = response.body.get("error")
    invalid_key = response.body.get("meta", {}).get("invalid_key")
    if error == "missing_api_key" or invalid_key:
        pytest.skip(
            "ReqRes rejected the configured API key. Update x-api-key in data/login_cases.yaml."
        )
