# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 认证服务层
"""

from typing import Optional
from sqlalchemy.orm import Session
from dao.auth_dao import AuthDAO
from dao.user_dao import UserDAO
from db.models import User


class AuthService:
    """认证服务"""

    @staticmethod
    def login(db: Session, account: str, password: str) -> dict:
        """
        用户登录
        :return: {"success": bool, "user": User, "message": str}
        """
        if not account or not password:
            return {"success": False, "message": "账号和密码不能为空"}

        user = AuthDAO.login(db, account, password)
        if user:
            return {"success": True, "user": user, "message": "登录成功"}
        return {"success": False, "message": "账号或密码错误"}

    @staticmethod
    def change_password(db: Session, user_id: int, old_password: str, new_password: str) -> dict:
        """修改密码"""
        user = AuthDAO.get_by_id(db, user_id)
        if not user:
            return {"success": False, "message": "用户不存在"}

        # 验证旧密码
        from db.database import verify_password
        if not verify_password(old_password, user.password_hash):
            return {"success": False, "message": "原密码错误"}

        # 更新密码
        UserDAO.update_password(db, user_id, new_password)
        return {"success": True, "message": "密码修改成功"}
