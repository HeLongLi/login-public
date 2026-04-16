from __future__ import annotations

import time
from typing import Any

import requests

from common.config import load_env_config
from common.logger import get_logger
from common.models import ApiResponse


class ApiClient:
    def __init__(self) -> None:
        # 读取环境配置，例如 base_url、默认请求头、超时等。
        self.config = load_env_config()
        # 配置文件是 env.yaml
        # self.config 是这个配置文件被读取、筛选、合并后的 Python 字典结果
        # ApiClient 后续发请求时都依赖这份 self.config
        # 你可以把关系记成：
        # env.yaml → load_env_config() → self.config → ApiClient 使用

        # Session 的作用是复用连接并保存 cookie，便于演示会话保持。
        self.session = requests.Session()
        self.logger = get_logger(self.__class__.__name__)
        # 把默认请求头提前放到 Session 上，后面每个请求都会自动带上。
        self.session.headers.update(self.config.get("default_headers", {}))

    def send(self, request_config: dict[str, Any]) -> ApiResponse:
        # 统一从 request_config 中取出每次请求所需的信息。
        method = request_config["method"].upper()
        base_url_key = request_config.get("base_url_key", "api")
        url = self._build_url(base_url_key, request_config["path"])
        # 从当前用例的请求头，临时取出来的 headers
        headers = request_config.get("headers", {})
        json_body = request_config.get("json")
        form_data = request_config.get("data")
        params = request_config.get("params")
        timeout = request_config.get("timeout", self.config["timeout"])
        verify = request_config.get("verify", self.config["verify_ssl"])
        allow_redirects = request_config.get("allow_redirects", True)

        # 记录耗时，方便后面写入测试结果库。
        start = time.perf_counter()
        # 发送请求，把响应结果保存到 response
        response = self.session.request(
            method=method,
            url=url,
            headers=headers,
            json=json_body,
            data=form_data,
            params=params,
            timeout=timeout,
            verify=verify,
            allow_redirects=allow_redirects,
        )
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        # 优先尝试把响应解析为 JSON；如果失败，就保留原始文本。
        body: Any
        try:
            body = response.json()
        except ValueError:
            body = response.text

        # 这份 payload 会被后续结果记录模块写入数据库，便于排查问题。
        payload = {
            "headers": headers,
            "json": json_body,
            "data": form_data,
            "params": params,
        }
        self.logger.info("%s %s -> %s", method, url, response.status_code)
        return ApiResponse(
            status_code=response.status_code,
            headers=dict(response.headers),
            cookies=self.session.cookies.get_dict(),
            body=body,
            text=response.text,
            elapsed_ms=elapsed_ms,
            request_url=url,
            request_method=method,
            request_payload=payload,
        )

    def _build_url(self, base_url_key: str, path: str) -> str:
        # 不同接口组可以走不同的基础域名。
        # 例如 api -> reqres，session -> httpbin。
        key_to_field = {
            "api": "api_base_url",
            "session": "session_base_url",
        }
        base_url = self.config[key_to_field.get(base_url_key, "api_base_url")].rstrip(
            "/"
        )
        path = path if path.startswith("/") else f"/{path}"
        return f"{base_url}{path}"
