from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

import pymysql
from pymysql.cursors import DictCursor

from common.config import load_db_config
from common.logger import get_logger


class DBHelper:
    def __init__(self) -> None:
        # 读取数据库配置并初始化数据库可用状态。
        self.config = load_db_config()
        self.logger = get_logger(self.__class__.__name__)
        self.available = False
        self.unavailable_reason = ""
        # 创建对象时就尝试建库建表，确保后续记录结果时直接可用。
        self._ensure_database_and_tables()

    def _ensure_database_and_tables(self) -> None:
        try:
            # 先连到 MySQL 服务本身，此时还不指定 database，目的是先建库。
            admin_conn = pymysql.connect(
                host=self.config["host"],
                port=int(self.config["port"]),
                user=self.config["user"],
                password=self.config["password"],
                charset=self.config.get("charset", "utf8mb4"),
                connect_timeout=int(self.config.get("connect_timeout", 5)),
                cursorclass=DictCursor,
                autocommit=True,
            )
            try:
                with admin_conn.cursor() as cursor:
                    cursor.execute(
                        f"CREATE DATABASE IF NOT EXISTS `{self.config['database']}` "
                        f"DEFAULT CHARACTER SET {self.config.get('charset', 'utf8mb4')}"
                    )
            finally:
                admin_conn.close()

            # 再连接到刚创建/已存在的项目数据库，创建业务需要的两张表。
            with self.connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        CREATE TABLE IF NOT EXISTS test_run (
                            id BIGINT PRIMARY KEY AUTO_INCREMENT,
                            run_no VARCHAR(64) NOT NULL UNIQUE,
                            env VARCHAR(32) NOT NULL,
                            started_at DATETIME NOT NULL,
                            finished_at DATETIME NOT NULL,
                            total INT NOT NULL,
                            passed INT NOT NULL,
                            failed INT NOT NULL,
                            status VARCHAR(16) NOT NULL
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                        """
                    )
                    cursor.execute(
                        """
                        CREATE TABLE IF NOT EXISTS test_result (
                            id BIGINT PRIMARY KEY AUTO_INCREMENT,
                            run_no VARCHAR(64) NOT NULL,
                            case_id VARCHAR(64) NOT NULL,
                            case_title VARCHAR(255) NOT NULL,
                            api_name VARCHAR(64) NOT NULL,
                            request_method VARCHAR(16) NOT NULL,
                            request_url VARCHAR(255) NOT NULL,
                            request_data JSON NULL,
                            expected_summary TEXT NULL,
                            actual_status INT NOT NULL,
                            actual_response JSON NULL,
                            assertion_result VARCHAR(16) NOT NULL,
                            error_message TEXT NULL,
                            response_time_ms INT NOT NULL,
                            created_at DATETIME NOT NULL
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                        """
                    )
                conn.commit()
            self.available = True
        except pymysql.MySQLError as exc:
            # 如果 MySQL 不可用，不让整个测试崩掉，而是记录原因并跳过落库。
            self.available = False
            self.unavailable_reason = str(exc)
            self.logger.warning("MySQL unavailable, result recording disabled: %s", exc)

    @contextmanager
    def connection(self) -> Iterator[pymysql.connections.Connection]:
        # 用 contextmanager 包装连接，确保用完后自动关闭。
        conn = pymysql.connect(
            host=self.config["host"],
            port=int(self.config["port"]),
            user=self.config["user"],
            password=self.config["password"],
            database=self.config["database"],
            charset=self.config.get("charset", "utf8mb4"),
            connect_timeout=int(self.config.get("connect_timeout", 5)),
            cursorclass=DictCursor,
            autocommit=False,
        )
        try:
            yield conn
        finally:
            conn.close()

    def execute(self, sql: str, params: tuple[Any, ...]) -> None:
        # 外部只需要调用 execute，不用重复写连接和提交逻辑。
        if not self.available:
            return
        with self.connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
            conn.commit()
