# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 库存服务层
"""

from typing import List, Optional, Dict, Any
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session

from dao.stock_dao import StockDAO
from dao.inbound_dao import InboundDAO
from dao.outbound_dao import OutboundDAO


class StockService:
    """库存服务"""

    @staticmethod
    def get_current_stock(db: Session, canteen_id: int, year: int = None,
                          month: int = None) -> List[Dict]:
        """
        获取当前库存列表
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            year: 年份，默认当前年
            month: 月份，默认当前月
            
        Returns:
            库存列表
        """
        today = date.today()
        year = year or today.year
        month = month or today.month
        
        snapshots = StockDAO.get_all_foods_with_stock(db, canteen_id, year, month)
        
        result = []
        for s in snapshots:
            result.append({
                "food_name": s.food_name,
                "category_id": s.category_id,
                "category_name": s.category.name if s.category else "",
                "initial_stock": float(s.initial_stock),
                "total_inbound": float(s.total_inbound),
                "total_outbound": float(s.total_outbound),
                "current_stock": float(s.current_stock),
                "reference_price": float(s.reference_price),
                "stock_value": float(s.stock_value)
            })
        
        return result

    @staticmethod
    def set_initial_stock(db: Session, canteen_id: int, food_name: str,
                          category_id: str, year: int, month: int,
                          initial_stock: float) -> Dict:
        """
        设置期初库存
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            food_name: 食材名称
            category_id: 类别ID
            year: 年份
            month: 月份
            initial_stock: 期初库存量
            
        Returns:
            操作结果
        """
        snapshot = StockDAO.set_initial_stock(
            db, canteen_id, food_name, category_id,
            year, month, Decimal(str(initial_stock))
        )
        
        return {
            "success": True,
            "food_name": food_name,
            "initial_stock": float(snapshot.initial_stock),
            "current_stock": float(snapshot.current_stock)
        }

    @staticmethod
    def get_stock_alerts(db: Session, canteen_id: int) -> Dict:
        """
        获取库存预警信息
        
        Returns:
            {
                "low_stock": [...],  # 库存不足
                "near_expiry": [...]  # 临期食材
            }
        """
        # 库存不足预警
        low_stock = StockDAO.get_low_stock(db, canteen_id)
        low_stock_list = []
        for s in low_stock:
            low_stock_list.append({
                "food_name": s.food_name,
                "category_id": s.category_id,
                "category_name": s.category.name if s.category else "",
                "current_stock": float(s.current_stock),
                "threshold": float(s.category.alert_threshold) if s.category else 2
            })
        
        # 临期预警
        near_expiry = StockDAO.get_near_expiry(db, canteen_id, days=90)
        near_expiry_list = []
        for d in near_expiry:
            near_expiry_list.append({
                "food_name": d.food_name,
                "inbound_date": d.main.inbound_date.strftime("%Y-%m-%d") if d.main else "",
                "expiry_date": d.expiry_date.strftime("%Y-%m-%d") if d.expiry_date else "",
                "quantity": float(d.quantity),
                "days_left": (d.expiry_date - date.today()).days if d.expiry_date else 0
            })
        
        return {
            "low_stock": low_stock_list,
            "near_expiry": near_expiry_list
        }

    @staticmethod
    def get_food_stock_history(db: Session, canteen_id: int, food_name: str,
                                year: int, month: int) -> Dict:
        """
        获取某食材的库存变动明细
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            food_name: 食材名称
            year: 年份
            month: 月份
            
        Returns:
            库存变动记录
        """
        # 获取库存快照
        snapshot = StockDAO.get_snapshot(db, canteen_id, food_name, year, month)
        
        # 获取入库记录
        inbound_records = InboundDAO.get_food_inbound_sum(db, food_name, canteen_id, year, month)
        
        # 获取出库记录
        outbound_records = OutboundDAO.get_food_outbound_sum(db, food_name, canteen_id, year, month)
        
        return {
            "food_name": food_name,
            "initial_stock": float(snapshot.initial_stock) if snapshot else 0,
            "total_inbound": float(inbound_records['quantity']),
            "total_outbound": float(outbound_records['quantity']),
            "current_stock": float(snapshot.current_stock) if snapshot else 0,
            "inbound_amount": float(inbound_records['amount']),
            "outbound_amount": float(outbound_records['amount'])
        }

    @staticmethod
    def refresh_stock_snapshot(db: Session, canteen_id: int, year: int, month: int) -> Dict:
        """
        刷新库存快照
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            year: 年份
            month: 月份
            
        Returns:
            刷新结果
        """
        snapshots = StockDAO.get_all_foods_with_stock(db, canteen_id, year, month)
        
        return {
            "success": True,
            "count": len(snapshots),
            "year": year,
            "month": month
        }
