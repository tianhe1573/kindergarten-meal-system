# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 供应商服务层
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from dao.supplier_dao import SupplierDAO


class SupplierService:
    """供应商服务"""

    @staticmethod
    def create_supplier(db: Session, name: str, contact: str = None,
                        phone: str = None, address: str = None,
                        remark: str = None) -> Dict:
        """
        创建供应商
        
        Args:
            db: 数据库会话
            name: 供应商名称
            contact: 联系人
            phone: 联系电话
            address: 地址
            remark: 备注
            
        Returns:
            创建结果
        """
        # 检查是否已存在
        existing = SupplierDAO.get_by_name(db, name)
        if existing:
            return {
                "success": False,
                "message": f"供应商 '{name}' 已存在"
            }
        
        supplier = SupplierDAO.create(db, name, contact, phone, address, remark)
        
        return {
            "success": True,
            "id": supplier.id,
            "name": supplier.name
        }

    @staticmethod
    def update_supplier(db: Session, supplier_id: int, name: str = None,
                        contact: str = None, phone: str = None,
                        address: str = None, remark: str = None) -> Dict:
        """
        更新供应商信息
        
        Args:
            db: 数据库会话
            supplier_id: 供应商ID
            其他参数可选更新
            
        Returns:
            更新结果
        """
        supplier = SupplierDAO.get_by_id(db, supplier_id)
        if not supplier:
            return {
                "success": False,
                "message": "供应商不存在"
            }
        
        if name:
            supplier.name = name
        if contact is not None:
            supplier.contact = contact
        if phone is not None:
            supplier.phone = phone
        if address is not None:
            supplier.address = address
        if remark is not None:
            supplier.remark = remark
        
        db.commit()
        
        return {
            "success": True,
            "id": supplier.id,
            "name": supplier.name
        }

    @staticmethod
    def delete_supplier(db: Session, supplier_id: int) -> Dict:
        """
        删除供应商（软删除）
        
        Args:
            db: 数据库会话
            supplier_id: 供应商ID
            
        Returns:
            删除结果
        """
        supplier = SupplierDAO.get_by_id(db, supplier_id)
        if not supplier:
            return {
                "success": False,
                "message": "供应商不存在"
            }
        
        # 检查是否有关联的入库记录
        from db.models import InboundMain
        count = db.query(InboundMain).filter(InboundMain.supplier_id == supplier_id).count()
        if count > 0:
            return {
                "success": False,
                "message": f"该供应商有 {count} 条入库记录，无法删除"
            }
        
        supplier.is_active = False
        db.commit()
        
        return {
            "success": True,
            "message": "供应商已停用"
        }

    @staticmethod
    def get_supplier_list(db: Session, active_only: bool = True) -> List[Dict]:
        """
        获取供应商列表
        
        Args:
            db: 数据库会话
            active_only: 是否只返回活跃供应商
            
        Returns:
            供应商列表
        """
        suppliers = SupplierDAO.get_all(db, active_only)
        
        result = []
        for s in suppliers:
            result.append({
                "id": s.id,
                "name": s.name,
                "contact": s.contact or "",
                "phone": s.phone or "",
                "address": s.address or "",
                "remark": s.remark or "",
                "is_active": s.is_active
            })
        
        return result

    @staticmethod
    def get_supplier_by_id(db: Session, supplier_id: int) -> Optional[Dict]:
        """获取供应商详情"""
        supplier = SupplierDAO.get_by_id(db, supplier_id)
        if not supplier:
            return None
        
        return {
            "id": supplier.id,
            "name": supplier.name,
            "contact": supplier.contact or "",
            "phone": supplier.phone or "",
            "address": supplier.address or "",
            "remark": supplier.remark or "",
            "is_active": supplier.is_active
        }

    @staticmethod
    def search_suppliers(db: Session, keyword: str) -> List[Dict]:
        """
        搜索供应商
        
        Args:
            db: 数据库会话
            keyword: 搜索关键词
            
        Returns:
            匹配的供应商列表
        """
        suppliers = SupplierDAO.search(db, keyword)
        
        result = []
        for s in suppliers:
            result.append({
                "id": s.id,
                "name": s.name,
                "contact": s.contact or "",
                "phone": s.phone or ""
            })
        
        return result
