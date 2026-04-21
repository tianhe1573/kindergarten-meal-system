# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 用户管理数据访问层
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from db.models import User
from db.database import hash_password


class UserDAO:
    """用户管理数据访问"""

    @staticmethod
    def get_all(db: Session, active_only: bool = True) -> List[User]:
        """获取所有用户"""
        query = db.query(User)
        if active_only:
            query = query.filter(User.is_active == True)
        return query.all()

    @staticmethod
    def get_by_id(db: Session, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def get_by_account(db: Session, account: str) -> Optional[User]:
        """根据账号获取用户"""
        return db.query(User).filter(User.account == account).first()

    @staticmethod
    def create(db: Session, account: str, password: str, role: str = "keeper") -> User:
        """创建用户"""
        user = User(
            account=account,
            password_hash=hash_password(password),
            role=role
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_password(db: Session, user_id: int, new_password: str) -> Optional[User]:
        """更新密码"""
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.password_hash = hash_password(new_password)
            db.commit()
            db.refresh(user)
        return user

    @staticmethod
    def update_role(db: Session, user_id: int, role: str) -> Optional[User]:
        """更新角色"""
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.role = role
            db.commit()
            db.refresh(user)
        return user

    @staticmethod
    def delete(db: Session, user_id: int) -> bool:
        """删除用户（软删除）"""
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.is_active = False
            db.commit()
            return True
        return False
