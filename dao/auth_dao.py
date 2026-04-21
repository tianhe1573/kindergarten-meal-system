# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 认证数据访问层
"""

from typing import Optional
from sqlalchemy.orm import Session
from db.models import User
from db.database import verify_password


class AuthDAO:
    """认证数据访问"""

    @staticmethod
    def login(db: Session, account: str, password: str) -> Optional[User]:
        """
        登录验证
        :param db: 数据库会话
        :param account: 账号
        :param password: 密码（明文）
        :return: 验证成功返回 User 对象，失败返回 None
        """
        user = db.query(User).filter(
            User.account == account,
            User.is_active == True
        ).first()

        if user and verify_password(password, user.password_hash):
            return user
        return None

    @staticmethod
    def get_by_account(db: Session, account: str) -> Optional[User]:
        """根据账号获取用户"""
        return db.query(User).filter(User.account == account).first()

    @staticmethod
    def get_by_id(db: Session, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return db.query(User).filter(User.id == user_id).first()
