# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 人员名单数据访问层
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from db.models import Staff


class StaffDAO:
    """人员名单数据访问"""

    @staticmethod
    def get_all(db: Session, role: str = None, active_only: bool = True) -> List[Staff]:
        """获取人员列表"""
        query = db.query(Staff)
        if active_only:
            query = query.filter(Staff.is_active == True)
        if role:
            query = query.filter(Staff.role == role)
        return query.all()

    @staticmethod
    def get_receivers(db: Session) -> List[Staff]:
        """获取领用人名单"""
        return StaffDAO.get_all(db, role="receiver")

    @staticmethod
    def get_agents(db: Session) -> List[Staff]:
        """获取经手人名单"""
        return StaffDAO.get_all(db, role="agent")

    @staticmethod
    def get_keepers(db: Session) -> List[Staff]:
        """获取仓管员名单"""
        return StaffDAO.get_all(db, role="keeper")

    @staticmethod
    def get_by_id(db: Session, staff_id: int) -> Optional[Staff]:
        """根据ID获取人员"""
        return db.query(Staff).filter(Staff.id == staff_id).first()

    @staticmethod
    def create(db: Session, name: str, role: str) -> Staff:
        """创建人员"""
        staff = Staff(name=name, role=role)
        db.add(staff)
        db.commit()
        db.refresh(staff)
        return staff

    @staticmethod
    def update(db: Session, staff_id: int, **kwargs) -> Optional[Staff]:
        """更新人员"""
        staff = db.query(Staff).filter(Staff.id == staff_id).first()
        if staff:
            for key, value in kwargs.items():
                if hasattr(staff, key):
                    setattr(staff, key, value)
            db.commit()
            db.refresh(staff)
        return staff

    @staticmethod
    def delete(db: Session, staff_id: int) -> bool:
        """删除人员（软删除）"""
        staff = db.query(Staff).filter(Staff.id == staff_id).first()
        if staff:
            staff.is_active = False
            db.commit()
            return True
        return False
