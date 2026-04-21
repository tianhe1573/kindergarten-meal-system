# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 食材服务层
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from dao.food_dao import FoodDAO
from dao.category_dao import CategoryDAO
from db.models import Food, Category


class FoodService:
    """食材服务"""

    @staticmethod
    def create_food(db: Session, name: str, category_id: str,
                    unit: str = "斤") -> Dict:
        """
        创建食材
        
        Args:
            db: 数据库会话
            name: 食材名称
            category_id: 类别ID
            unit: 单位
            
        Returns:
            创建结果
        """
        # 检查类别是否存在
        category = CategoryDAO.get_by_id(db, category_id)
        if not category:
            return {
                "success": False,
                "message": f"类别 '{category_id}' 不存在"
            }
        
        # 检查是否已存在
        existing = FoodDAO.get_by_name(db, name, category_id)
        if existing:
            return {
                "success": False,
                "message": f"食材 '{name}' 已存在于该类别中"
            }
        
        food = FoodDAO.create(db, name, category_id, unit)
        
        return {
            "success": True,
            "id": food.id,
            "name": food.name,
            "category_id": food.category_id
        }

    @staticmethod
    def get_food_list(db: Session, category_id: str = None,
                       active_only: bool = True) -> List[Dict]:
        """
        获取食材列表
        
        Args:
            db: 数据库会话
            category_id: 类别筛选
            active_only: 是否只返回活跃食材
            
        Returns:
            食材列表
        """
        if category_id:
            foods = FoodDAO.get_by_category(db, category_id, active_only)
        else:
            foods = FoodDAO.get_all(db, active_only)
        
        result = []
        for f in foods:
            result.append({
                "id": f.id,
                "name": f.name,
                "category_id": f.category_id,
                "category_name": f.category.name if f.category else "",
                "unit": f.default_unit or "斤",  # Food 模型使用 default_unit
                "is_active": f.is_active
            })
        
        return result

    @staticmethod
    def get_food_by_id(db: Session, food_id: int) -> Optional[Dict]:
        """获取食材详情"""
        food = FoodDAO.get_by_id(db, food_id)
        if not food:
            return None
        
        return {
            "id": food.id,
            "name": food.name,
            "category_id": food.category_id,
            "category_name": food.category.name if food.category else "",
            "unit": food.default_unit or "斤",  # Food 模型使用 default_unit
            "is_active": food.is_active
        }

    @staticmethod
    def search_foods(db: Session, keyword: str,
                     category_id: str = None) -> List[Dict]:
        """
        搜索食材
        
        Args:
            db: 数据库会话
            keyword: 搜索关键词
            category_id: 类别筛选
            
        Returns:
            匹配的食材列表
        """
        foods = FoodDAO.search(db, keyword, category_id)
        
        result = []
        for f in foods:
            result.append({
                "id": f.id,
                "name": f.name,
                "category_id": f.category_id,
                "category_name": f.category.name if f.category else "",
                "unit": f.default_unit or "斤"
            })
        
        return result

    @staticmethod
    def get_foods_by_category(db: Session) -> Dict[str, List[Dict]]:
        """
        按类别分组获取所有食材
        
        Returns:
            {类别ID: [食材列表]}
        """
        foods = FoodDAO.get_all(db, active_only=True)
        
        result = {}
        for f in foods:
            if f.category_id not in result:
                result[f.category_id] = []
            result[f.category_id].append({
                "id": f.id,
                "name": f.name,
                "unit": f.default_unit or "斤"
            })
        
        return result

    @staticmethod
    def get_recent_price(db: Session, food_name: str, canteen_id: int) -> Optional[float]:
        """
        获取食材最近入库单价
        
        Args:
            db: 数据库会话
            food_name: 食材名称
            canteen_id: 食堂ID
            
        Returns:
            最近单价，无记录返回None
        """
        from dao.inbound_dao import InboundDAO
        return InboundDAO.get_latest_price(db, food_name, canteen_id)
