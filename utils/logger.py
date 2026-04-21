# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 日志配置模块

提供统一的日志配置和管理功能
"""

import os
import logging
import logging.handlers
from datetime import datetime
from typing import Optional


def setup_logger(
    name: str = "kms",
    log_dir: str = None,
    log_file: str = None,
    level: int = logging.INFO,
    console: bool = True,
    file_enabled: bool = True
) -> logging.Logger:
    """
    配置日志记录器

    Args:
        name: 日志记录器名称
        log_dir: 日志目录（默认: 项目目录/logs）
        log_file: 日志文件名（默认: kms_YYYYMMDD.log）
        level: 日志级别
        console: 是否输出到控制台
        file_enabled: 是否输出到文件

    Returns:
        配置好的日志记录器
    """
    # 获取或创建 logger
    logger = logging.getLogger(name)

    # 避免重复配置
    if logger.handlers:
        return logger

    logger.setLevel(level)
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 控制台输出
    if console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # 文件输出
    if file_enabled:
        if log_dir is None:
            log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')

        os.makedirs(log_dir, exist_ok=True)

        if log_file is None:
            today = datetime.now().strftime('%Y%m%d')
            log_file = f'kms_{today}.log'

        log_path = os.path.join(log_dir, log_file)

        # 使用 RotatingFileHandler 限制文件大小
        file_handler = logging.handlers.RotatingFileHandler(
            log_path,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


# 默认日志记录器
default_logger = setup_logger()


def get_logger(name: str = None) -> logging.Logger:
    """
    获取日志记录器

    Args:
        name: 模块名称（可选），用于在日志中标识来源

    Returns:
        日志记录器
    """
    if name:
        return logging.getLogger(f"kms.{name}")
    return default_logger


class LogContext:
    """日志上下文管理器 - 用于记录函数执行"""

    def __init__(self, logger: logging.Logger, operation: str, **context):
        self.logger = logger
        self.operation = operation
        self.context = context
        self.start_time = None

    def __enter__(self):
        self.start_time = datetime.now()
        context_str = " ".join([f"{k}={v}" for k, v in self.context.items()])
        self.logger.info(f"[开始] {self.operation} {context_str}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.now() - self.start_time).total_seconds()
        if exc_type is None:
            self.logger.info(
                f"[完成] {self.operation} 耗时 {duration:.3f}s "
                + " ".join([f"{k}={v}" for k, v in self.context.items()])
            )
        else:
            self.logger.error(
                f"[失败] {self.operation} 耗时 {duration:.3f}s 错误: {exc_val} "
                + " ".join([f"{k}={v}" for k, v in self.context.items()])
            )
        return False  # 不吞没异常


def log_operation(operation: str):
    """
    操作日志装饰器

    使用方式:
        @log_operation("创建入库单")
        def create_inbound(db, data):
            pass
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)
            start_time = datetime.now()

            logger.info(f"[开始] {operation}")

            try:
                result = func(*args, **kwargs)
                duration = (datetime.now() - start_time).total_seconds()
                logger.info(f"[完成] {operation} 耗时 {duration:.3f}s")
                return result
            except Exception as e:
                duration = (datetime.now() - start_time).total_seconds()
                logger.error(f"[失败] {operation} 耗时 {duration:.3f}s 错误: {str(e)}")
                raise

        return wrapper
    return decorator


# 业务日志函数
def log_inbound(doc_no: str, canteen_id: int, amount: float, operator: str = None):
    """记录入库操作"""
    logger = get_logger("inbound")
    operator_str = f" 操作人:{operator}" if operator else ""
    logger.info(f"入库完成 单据号:{doc_no} 食堂:{canteen_id} 金额:{amount:.2f}{operator_str}")


def log_outbound(doc_no: str, canteen_id: int, amount: float, source: str, operator: str = None):
    """记录出库操作"""
    logger = get_logger("outbound")
    operator_str = f" 操作人:{operator}" if operator else ""
    logger.info(f"出库完成 单据号:{doc_no} 食堂:{canteen_id} 金额:{amount:.2f} 来源:{source}{operator_str}")


def log_alert(alert_type: str, message: str):
    """记录预警信息"""
    logger = get_logger("alert")
    logger.warning(f"[预警:{alert_type}] {message}")


def log_error(error_type: str, message: str, details: str = None):
    """记录错误"""
    logger = get_logger("error")
    detail_str = f" 详情:{details}" if details else ""
    logger.error(f"[错误:{error_type}] {message}{detail_str}")
