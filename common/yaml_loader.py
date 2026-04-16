from __future__ import annotations

from pathlib import Path

import yaml

from common.config import PROJECT_ROOT
from common.models import LoginCase


class YamlDataLoader:
    def __init__(self, base_dir: Path | None = None) -> None:
        # 默认从 data 目录读取测试用例。
        self.base_dir = base_dir or PROJECT_ROOT / "data"

    def load_cases(self, relative_path: str) -> list[LoginCase]:
        # 读取一个 YAML 文件，并把每条用例转换成 LoginCase 对象。
        file_path = self.base_dir / relative_path
        with file_path.open("r", encoding="utf-8") as file:
            raw_cases = yaml.safe_load(file) or []

        cases: list[LoginCase] = []
        for item in raw_cases:
            case = LoginCase(
                case_id=item["case_id"],
                title=item["title"],
                api_name=item["api_name"],
                enabled=bool(item.get("enabled", True)),
                tags=list(item.get("tags", [])),
                request=item["request"],
                expected=item["expected"],
                follow_up=item.get("follow_up"),
            )
            if case.enabled:
                cases.append(case)
        return cases
