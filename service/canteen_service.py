# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 食堂服务层
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from dao.canteen_dao import CanteenDAO
from db.models import Canteen


class CanteenService:
    """食堂服务"""

    @staticmethod
    def get_all(db: Session) -> List[Canteen]:
        """获取所有食堂"""
        return CanteenDAO.get_all(db)

    @staticmethod
    def get_by_id(db: Session, canteen_id: int) -> Optional[Canteen]:
        """根据ID获取食堂"""
        return CanteenDAO.get_by_id(db, canteen_id)

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Canteen]:
        """根据名称获取食堂"""
        return CanteenDAO.get_by_name(db, name)
