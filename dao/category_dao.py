# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 食材类别数据访问层
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from db.models import Category


class CategoryDAO:
    """食材类别数据访问"""

    @staticmethod
    def get_all(db: Session) -> List[Category]:
        """获取所有类别"""
        return db.query(Category).all()

    @staticmethod
    def get_by_id(db: Session, category_id: str) -> Optional[Category]:
        """根据ID获取类别"""
        return db.query(Category).filter(Category.id == category_id).first()

    @staticmethod
    def get_alert_categories(db: Session) -> List[Category]:
        """获取需要库存预警的类别（阈值>0）"""
        return db.query(Category).filter(Category.alert_threshold > 0).all()

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Category]:
        """根据名称获取类别"""
        return db.query(Category).filter(Category.name == name).first()

    @staticmethod
    def get_all_names(db: Session) -> List[str]:
        """获取所有类别名称"""
        return [c.name for c in db.query(Category.name).all()]
