from __future__ import annotations

import logging


def get_logger(name: str) -> logging.Logger:
    # 用模块名或类名拿到一个 logger。
    logger = logging.getLogger(name)
    # 如果这个 logger 已经配过 handler，就直接复用，避免重复打印日志。
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    # 统一日志格式，方便观察请求时间、级别、来源和消息内容。
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )
    logger.addHandler(handler)
    # 不向根 logger 冒泡，避免一条日志打印两次。
    logger.propagate = False
    return logger
