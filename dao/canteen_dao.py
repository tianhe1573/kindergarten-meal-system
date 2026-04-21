# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 食堂数据访问层
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from db.models import Canteen


class CanteenDAO:
    """食堂数据访问"""

    @staticmethod
    def get_all(db: Session) -> List[Canteen]:
        """获取所有启用的食堂"""
        return db.query(Canteen).filter(Canteen.is_active == True).all()

    @staticmethod
    def get_by_id(db: Session, canteen_id: int) -> Optional[Canteen]:
        """根据ID获取食堂"""
        return db.query(Canteen).filter(Canteen.id == canteen_id).first()

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Canteen]:
        """根据名称获取食堂"""
        return db.query(Canteen).filter(Canteen.name == name).first()
