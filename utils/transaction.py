# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 统一事务管理模块

提供基于装饰器的事务管理功能，简化数据库事务处理
"""

import functools
import logging
from typing import Callable, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

# 配置日志
logger = logging.getLogger(__name__)


class TransactionManager:
    """事务管理器"""

    @staticmethod
    def commit_or_rollback(db: Session, error: Optional[Exception] = None) -> None:
        """
        统一的事务提交或回滚处理

        Args:
            db: 数据库会话
            error: 异常对象（如果有）
        """
        if error:
            logger.warning(f"事务回滚: {str(error)}")
            db.rollback()
        else:
            try:
                db.commit()
            except SQLAlchemyError as e:
                logger.error(f"事务提交失败: {str(e)}")
                db.rollback()
                raise


def with_transaction(func: Callable) -> Callable:
    """
    事务装饰器 - 自动处理提交和回滚

    使用方式:
        @with_transaction
        def my_function(db: Session, arg1, arg2):
            # 业务逻辑
            pass

    注意: 被装饰的函数必须包含 db: Session 参数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        # 查找 db 参数
        db = None
        if args and isinstance(args[0], Session):
            db = args[0]
        elif 'db' in kwargs:
            db = kwargs['db']

        if db is None:
            raise ValueError("被装饰的函数必须包含 db: Session 参数")

        try:
            result = func(*args, **kwargs)
            db.commit()
            return result
        except Exception as e:
            logger.error(f"函数 {func.__name__} 执行出错: {str(e)}")
            db.rollback()
            raise

    return wrapper


def with_transaction_safe(func: Callable) -> Callable:
    """
    安全事务装饰器 - 异常被捕获并返回错误信息

    使用方式:
        @with_transaction_safe
        def my_function(db: Session, arg1, arg2) -> dict:
            # 业务逻辑
            return {"success": True}
        # 返回 {"success": False, "error": "错误信息"} 如果出错

    注意: 被装饰的函数必须包含 db: Session 参数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> dict:
        # 查找 db 参数
        db = None
        if args and isinstance(args[0], Session):
            db = args[0]
        elif 'db' in kwargs:
            db = kwargs['db']

        if db is None:
            return {"success": False, "error": "缺少数据库会话"}

        try:
            result = func(*args, **kwargs)
            db.commit()
            if isinstance(result, dict):
                result.setdefault("success", True)
            return result
        except Exception as e:
            logger.error(f"函数 {func.__name__} 执行出错: {str(e)}")
            db.rollback()
            return {"success": False, "error": str(e)}

    return wrapper


class UnitOfWork:
    """
    工作单元模式 - 批量操作统一提交

    使用方式:
        with UnitOfWork(db) as uow:
            uow.add(supplier1)
            uow.add(supplier2)
            uow.add(supplier3)
        # 退出 with 块时自动 commit，如果异常则 rollback
    """

    def __init__(self, db: Session):
        self.db = db
        self._operations = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            logger.warning(f"UnitOfWork 回滚: {str(exc_val)}")
            self.db.rollback()
            return False
        try:
            self.db.commit()
            return True
        except SQLAlchemyError as e:
            logger.error(f"UnitOfWork 提交失败: {str(e)}")
            self.db.rollback()
            raise

    def add(self, obj: Any) -> None:
        """添加对象到会话"""
        self.db.add(obj)

    def delete(self, obj: Any) -> None:
        """从会话删除对象"""
        self.db.delete(obj)


def batch_commit(db: Session, operations: list) -> bool:
    """
    批量操作统一提交

    Args:
        db: 数据库会话
        operations: 操作列表，每个元素是 lambda 或 callable

    Returns:
        True 成功，False 失败

    使用方式:
        success = batch_commit(db, [
            lambda: dao.create(db, data1),
            lambda: dao.create(db, data2),
            lambda: dao.update(db, data3),
        ])
    """
    try:
        for op in operations:
            if callable(op):
                op()
        db.commit()
        return True
    except Exception as e:
        logger.error(f"批量操作失败: {str(e)}")
        db.rollback()
        return False
