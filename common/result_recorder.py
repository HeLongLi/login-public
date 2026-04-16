from __future__ import annotations

import json
from datetime import datetime
from typing import Any
from uuid import uuid4

from common.config import load_env_config
from common.db_helper import DBHelper
from common.logger import get_logger
from common.models import ApiResponse, AssertResult, LoginCase


class ResultRecorder:
    def __init__(self) -> None:
        # 初始化当前测试轮次的基础信息。
        self.logger = get_logger(self.__class__.__name__)
        self.env = load_env_config()["current_env"]
        self.db_helper = DBHelper()
        # run_no 类似“本次测试批次号”，便于把一轮执行中的数据关联起来。
        self.run_no = f"RUN-{datetime.now():%Y%m%d%H%M%S}-{uuid4().hex[:6]}"
        self.started_at = datetime.now()
        self.case_results: list[dict[str, Any]] = []

    def record_case(
        self,
        case: LoginCase,
        response: ApiResponse,
        assert_result: AssertResult,
        error_message: str = "",
    ) -> None:
        # 把一条用例的执行结果整理成可直接入库的结构。
        row = {
            "run_no": self.run_no,
            "case_id": case.case_id,
            "case_title": case.title,
            "api_name": case.api_name,
            "request_method": response.request_method,
            "request_url": response.request_url,
            "request_data": json.dumps(response.request_payload, ensure_ascii=False),
            "expected_summary": json.dumps(case.expected, ensure_ascii=False),
            "actual_status": response.status_code,
            "actual_response": json.dumps(response.body, ensure_ascii=False),
            "assertion_result": "PASS" if assert_result.passed else "FAIL",
            "error_message": error_message or assert_result.message,
            "response_time_ms": response.elapsed_ms,
            "created_at": datetime.now(),
        }
        # 先存到内存里，后面生成 test_run 汇总时会用到。
        self.case_results.append(row)
        # 再写入 test_result 表，保存单条用例明细。
        self.db_helper.execute(
            """
            INSERT INTO test_result (
                run_no, case_id, case_title, api_name, request_method, request_url,
                request_data, expected_summary, actual_status, actual_response,
                assertion_result, error_message, response_time_ms, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                row["run_no"],
                row["case_id"],
                row["case_title"],
                row["api_name"],
                row["request_method"],
                row["request_url"],
                row["request_data"],
                row["expected_summary"],
                row["actual_status"],
                row["actual_response"],
                row["assertion_result"],
                row["error_message"],
                row["response_time_ms"],
                row["created_at"],
            ),
        )

    def finalize_run(self, exitstatus: int) -> None:
        # 整个 pytest 会话结束时，汇总本轮执行结果并写入 test_run 表。
        finished_at = datetime.now()
        total = len(self.case_results)
        passed = sum(1 for row in self.case_results if row["assertion_result"] == "PASS")
        failed = total - passed
        status = "PASS" if exitstatus == 0 and failed == 0 else "FAIL"

        self.db_helper.execute(
            """
            INSERT INTO test_run (
                run_no, env, started_at, finished_at, total, passed, failed, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                env = VALUES(env),
                started_at = VALUES(started_at),
                finished_at = VALUES(finished_at),
                total = VALUES(total),
                passed = VALUES(passed),
                failed = VALUES(failed),
                status = VALUES(status)
            """,
            (
                self.run_no,
                self.env,
                self.started_at,
                finished_at,
                total,
                passed,
                failed,
                status,
            ),
        )
        if not self.db_helper.available:
            self.logger.warning(
                "Result summary not written to MySQL: %s", self.db_helper.unavailable_reason
            )


# 全局单例：pytest 运行时所有用例都复用同一个记录器。
result_recorder = ResultRecorder()
