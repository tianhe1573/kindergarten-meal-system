# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 供应商数据访问层
"""

from typing import List, Optional
from datetime import date
from sqlalchemy.orm import Session
from db.models import Supplier, SupplierChangeLog


class SupplierDAO:
    """供应商数据访问"""

    @staticmethod
    def get_all(db: Session, active_only: bool = False) -> List[Supplier]:
        """获取所有供应商"""
        query = db.query(Supplier)
        if active_only:
            query = query.filter(Supplier.status == "active")
        return query.all()

    @staticmethod
    def get_active(db: Session) -> List[Supplier]:
        """获取当前有效供应商"""
        return db.query(Supplier).filter(Supplier.status == "active").all()

    @staticmethod
    def get_by_id(db: Session, supplier_id: int) -> Optional[Supplier]:
        """根据ID获取供应商"""
        return db.query(Supplier).filter(Supplier.id == supplier_id).first()

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Supplier]:
        """根据名称获取供应商"""
        return db.query(Supplier).filter(Supplier.name == name).first()

    @staticmethod
    def create(db: Session, name: str, phone: str = None, address: str = None,
               status: str = "active") -> Supplier:
        """创建供应商"""
        supplier = Supplier(name=name, phone=phone, address=address, status=status)
        db.add(supplier)
        db.commit()
        db.refresh(supplier)
        return supplier

    @staticmethod
    def update(db: Session, supplier_id: int, **kwargs) -> Optional[Supplier]:
        """更新供应商"""
        supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
        if supplier:
            for key, value in kwargs.items():
                if hasattr(supplier, key):
                    setattr(supplier, key, value)
            db.commit()
            db.refresh(supplier)
        return supplier

    @staticmethod
    def set_historical(db: Session, supplier_id: int) -> Optional[Supplier]:
        """将供应商设为历史"""
        return SupplierDAO.update(db, supplier_id, status="historical")

    @staticmethod
    def log_change(db: Session, old_id: int, new_id: int, change_date: date,
                   reason: str = None, operator: str = None) -> SupplierChangeLog:
        """记录供应商变更"""
        log = SupplierChangeLog(
            change_date=change_date,
            old_supplier_id=old_id,
            new_supplier_id=new_id,
            reason=reason,
            operator=operator
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    @staticmethod
    def get_change_logs(db: Session, limit: int = 50) -> List[SupplierChangeLog]:
        """获取供应商变更记录"""
        return db.query(SupplierChangeLog).order_by(
            SupplierChangeLog.change_date.desc()
        ).limit(limit).all()
