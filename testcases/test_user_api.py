from __future__ import annotations

import json

import allure
import pytest
from requests.exceptions import RequestException

from common.assertions import ResponseAssertor
from common.models import LoginCase
from common.result_recorder import result_recorder
from common.yaml_loader import YamlDataLoader


loader = YamlDataLoader()
USER_CASES = loader.load_cases("user_cases.yaml")


@allure.feature("Public User API")
@pytest.mark.parametrize("case", USER_CASES, ids=[case.case_id for case in USER_CASES])
def test_public_user_api(case: LoginCase, api_client) -> None:
    allure.dynamic.title(case.title)
    allure.dynamic.tag(*case.tags)

    api_key = (case.request.get("headers", {}) or {}).get("x-api-key", "").strip()
    if not api_key:
        pytest.skip(
            "ReqRes API key is not configured. Update x-api-key in data/user_cases.yaml."
        )

    try:
        response = api_client.send(case.request)
    except RequestException as exc:
        pytest.skip(f"External demo API is unreachable in current environment: {exc}")

    _skip_if_auth_blocked(response)
    assert_result = ResponseAssertor.assert_case(response, case.expected)
    final_result = assert_result
    error_message = ""
    _attach_case_artifacts(case, response)

    result_recorder.record_case(case, response, final_result, error_message)
    assert final_result.passed, final_result.message


def _attach_case_artifacts(case: LoginCase, response) -> None:
    allure.attach(
        json.dumps(case.request, ensure_ascii=False, indent=2),
        name="request",
        attachment_type=allure.attachment_type.JSON,
    )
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


def _skip_if_auth_blocked(response) -> None:
    if response.status_code != 401 or not isinstance(response.body, dict):
        return

    error = response.body.get("error")
    invalid_key = response.body.get("meta", {}).get("invalid_key")
    if error == "missing_api_key" or invalid_key:
        pytest.skip(
            "ReqRes rejected the configured API key. Update x-api-key in data/user_cases.yaml."
        )
