# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 人员服务层
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from dao.staff_dao import StaffDAO


class StaffService:
    """人员服务"""

    @staticmethod
    def create_staff(db: Session, name: str, staff_type: str,
                     phone: str = None, id_card: str = None,
                     remark: str = None) -> Dict:
        """
        创建人员
        
        Args:
            db: 数据库会话
            name: 姓名
            staff_type: 人员类型（handler/keeper/receiver）
            phone: 联系电话
            id_card: 身份证号
            remark: 备注
            
        Returns:
            创建结果
        """
        # 检查是否已存在
        existing = StaffDAO.get_by_name(db, name, staff_type)
        if existing:
            return {
                "success": False,
                "message": f"人员 '{name}' 已存在于该类型中"
            }
        
        staff = StaffDAO.create(db, name, staff_type, phone, id_card, remark)
        
        return {
            "success": True,
            "id": staff.id,
            "name": staff.name,
            "staff_type": staff.staff_type
        }

    @staticmethod
    def update_staff(db: Session, staff_id: int, name: str = None,
                     staff_type: str = None, phone: str = None,
                     id_card: str = None, remark: str = None) -> Dict:
        """
        更新人员信息
        
        Args:
            db: 数据库会话
            staff_id: 人员ID
            其他参数可选更新
            
        Returns:
            更新结果
        """
        staff = StaffDAO.get_by_id(db, staff_id)
        if not staff:
            return {
                "success": False,
                "message": "人员不存在"
            }
        
        if name:
            staff.name = name
        if staff_type:
            staff.staff_type = staff_type
        if phone is not None:
            staff.phone = phone
        if id_card is not None:
            staff.id_card = id_card
        if remark is not None:
            staff.remark = remark
        
        db.commit()
        
        return {
            "success": True,
            "id": staff.id,
            "name": staff.name
        }

    @staticmethod
    def delete_staff(db: Session, staff_id: int) -> Dict:
        """
        删除人员（软删除）
        
        Args:
            db: 数据库会话
            staff_id: 人员ID
            
        Returns:
            删除结果
        """
        staff = StaffDAO.get_by_id(db, staff_id)
        if not staff:
            return {
                "success": False,
                "message": "人员不存在"
            }
        
        staff.is_active = False
        db.commit()
        
        return {
            "success": True,
            "message": "人员已停用"
        }

    @staticmethod
    def get_staff_list(db: Session, staff_type: str = None,
                       active_only: bool = True) -> List[Dict]:
        """
        获取人员列表
        
        Args:
            db: 数据库会话
            staff_type: 人员类型筛选
            active_only: 是否只返回活跃人员
            
        Returns:
            人员列表
        """
        if staff_type:
            staff_list = StaffDAO.get_by_type(db, staff_type, active_only)
        else:
            staff_list = StaffDAO.get_all(db, active_only)
        
        result = []
        for s in staff_list:
            result.append({
                "id": s.id,
                "name": s.name,
                "staff_type": s.staff_type,
                "staff_type_name": StaffService._get_type_name(s.staff_type),
                "phone": s.phone or "",
                "id_card": s.id_card or "",
                "remark": s.remark or "",
                "is_active": s.is_active
            })
        
        return result

    @staticmethod
    def get_staff_by_id(db: Session, staff_id: int) -> Optional[Dict]:
        """获取人员详情"""
        staff = StaffDAO.get_by_id(db, staff_id)
        if not staff:
            return None
        
        return {
            "id": staff.id,
            "name": staff.name,
            "staff_type": staff.staff_type,
            "staff_type_name": StaffService._get_type_name(staff.staff_type),
            "phone": staff.phone or "",
            "id_card": staff.id_card or "",
            "remark": staff.remark or "",
            "is_active": staff.is_active
        }

    @staticmethod
    def get_handlers(db: Session) -> List[Dict]:
        """获取经手人列表"""
        return StaffService.get_staff_list(db, "handler")

    @staticmethod
    def get_keepers(db: Session) -> List[Dict]:
        """获取保管员列表"""
        return StaffService.get_staff_list(db, "keeper")

    @staticmethod
    def get_receivers(db: Session) -> List[Dict]:
        """获取领用人列表"""
        return StaffService.get_staff_list(db, "receiver")

    @staticmethod
    def _get_type_name(staff_type: str) -> str:
        """获取类型中文名"""
        type_names = {
            "handler": "经手人",
            "keeper": "保管员",
            "receiver": "领用人"
        }
        return type_names.get(staff_type, staff_type)
