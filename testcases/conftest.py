from __future__ import annotations

from collections.abc import Generator

import pytest

from common.http_client import ApiClient
from common.result_recorder import result_recorder
from common.yaml_loader import YamlDataLoader


@pytest.fixture(scope="session")
def api_client() -> Generator[ApiClient, None, None]:
    # 整个测试会话共用一个 ApiClient。
    # 这样 Session 中保存的 cookie 能在同一轮测试里持续复用。
    yield ApiClient()


@pytest.fixture(scope="session")
def yaml_loader() -> YamlDataLoader:
    # 如果其他测试文件也需要手动读 yaml，可以直接复用这个 fixture。
    return YamlDataLoader()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    # pytest 全部结束时，把整轮测试汇总写入 test_run 表。
    result_recorder.finalize_run(exitstatus)
