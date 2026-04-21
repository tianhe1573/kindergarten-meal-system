# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 食材名称库数据访问层
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from db.models import Food


class FoodDAO:
    """食材名称库数据访问"""

    @staticmethod
    def get_all(db: Session, active_only: bool = True) -> List[Food]:
        """获取所有食材"""
        query = db.query(Food)
        if active_only:
            query = query.filter(Food.is_active == True)
        return query.all()

    @staticmethod
    def get_by_id(db: Session, food_id: int) -> Optional[Food]:
        """根据ID获取食材"""
        return db.query(Food).filter(Food.id == food_id).first()

    @staticmethod
    def get_by_name(db: Session, name: str, category_id: str = None) -> Optional[Food]:
        """根据名称获取食材"""
        query = db.query(Food).filter(Food.name == name)
        if category_id:
            query = query.filter(Food.category_id == category_id)
        return query.first()

    @staticmethod
    def get_by_category(db: Session, category_id: str) -> List[Food]:
        """根据类别获取食材列表"""
        return db.query(Food).filter(
            Food.category_id == category_id,
            Food.is_active == True
        ).all()

    @staticmethod
    def get_unclassified_names(db: Session, canteen_id: int = None, limit: int = 15) -> List[str]:
        """获取未分类食材名称列表（直接从库存快照读取category_id为空的食材名）"""
        from db.models import StockSnapshot
        query = db.query(StockSnapshot.food_name).filter(
            StockSnapshot.category_id == ''
        )
        if canteen_id:
            query = query.filter(StockSnapshot.canteen_id == canteen_id)
        return [row[0] for row in query.distinct().limit(limit).all()]

    @staticmethod
    def search(db: Session, keyword: str, category_id: str = None, limit: int = 20) -> List[Food]:
        """搜索食材"""
        query = db.query(Food).filter(Food.is_active == True)
        if keyword:
            query = query.filter(Food.name.contains(keyword))
        if category_id:
            query = query.filter(Food.category_id == category_id)
        return query.limit(limit).all()

    @staticmethod
    def create(db: Session, name: str, category_id: str, unit: str = None) -> Food:
        """创建食材"""
        # SQLAlchemy 的 __init__ 只接受映射列作为参数
        print(f"DEBUG: FoodDAO.create called with name={name}, category_id={category_id}, unit={unit}")
        try:
            food = Food(
                name=name,
                category_id=category_id,
                default_unit=unit or "斤"
            )
            print(f"DEBUG: Food instance created successfully")
            db.add(food)
            db.commit()
            db.refresh(food)
            print(f"DEBUG: Food saved to database: id={food.id}, name={food.name}")
            return food
        except Exception as e:
            print(f"DEBUG: Error creating Food: {e}")
            import traceback
            traceback.print_exc()
            raise

    @staticmethod
    def update(db: Session, food_id: int, **kwargs) -> Optional[Food]:
        """更新食材"""
        food = db.query(Food).filter(Food.id == food_id).first()
        if food:
            for key, value in kwargs.items():
                if hasattr(food, key):
                    setattr(food, key, value)
            db.commit()
            db.refresh(food)
        return food

    @staticmethod
    def delete(db: Session, food_id: int) -> bool:
        """删除食材（软删除）"""
        food = db.query(Food).filter(Food.id == food_id).first()
        if food:
            food.is_active = False
            db.commit()
            return True
        return False
