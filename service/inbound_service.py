# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 入库服务层
"""

from typing import List, Optional, Dict, Any
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session

from dao.inbound_dao import InboundDAO
from dao.stock_dao import StockDAO
from utils.doc_no_generator import DocNoGenerator


class InboundService:
    """入库服务"""

    @staticmethod
    def create_inbound(db: Session, canteen_id: int, inbound_date: date,
                       details: List[Dict], supplier_id: int = None,
                       handler: str = None, keeper: str = None,
                       remark: str = None, created_by: str = None) -> Dict:
        """
        创建入库单
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            inbound_date: 入库日期
            details: 入库明细列表 [{"category_id": "S01", "food_name": "白菜", "unit": "斤", 
                                   "quantity": 10, "unit_price": 2.5, ...}]
            supplier_id: 供应商ID
            handler: 经手人
            keeper: 保管员
            remark: 备注
            created_by: 创建人
            
        Returns:
            {"success": True, "doc_no": "RK-20260419-001", "total_amount": 100.00}
        """
        # 生成单据号
        doc_no = DocNoGenerator.generate_inbound_no(db, inbound_date, canteen_id)
        
        # 创建主表
        main = InboundDAO.create_main(
            db, doc_no, inbound_date, canteen_id,
            supplier_id=supplier_id,
            handler=handler,
            keeper=keeper,
            remark=remark,
            source="manual",
            created_by=created_by
        )
        
        total_amount = Decimal('0')
        
        # 创建明细
        for i, detail in enumerate(details):
            quantity = Decimal(str(detail['quantity']))
            unit_price = Decimal(str(detail['unit_price']))
            amount = quantity * unit_price
            
            InboundDAO.create_detail(
                db, main.id, detail['category_id'], detail['food_name'],
                detail['unit'], quantity, unit_price, amount,
                spec=detail.get('spec'),
                expiry_date=detail.get('expiry_date'),
                storage_location=detail.get('storage_location'),
                seq_no=i + 1
            )
            
            total_amount += amount
        
        # 更新总金额
        main.total_amount = total_amount
        db.commit()
        
        return {
            "success": True,
            "doc_no": doc_no,
            "main_id": main.id,
            "total_amount": total_amount
        }

    @staticmethod
    def get_inbound_list(db: Session, canteen_id: int, year: int = None,
                         month: int = None, supplier_id: int = None,
                         category_id: str = None, food_name: str = None,
                         limit: int = 100, offset: int = 0) -> List[Dict]:
        """获取入库单列表"""
        mains = InboundDAO.query(
            db, canteen_id, year, month, category_id, supplier_id, food_name,
            limit, offset
        )
        
        result = []
        for main in mains:
            result.append({
                "id": main.id,
                "doc_no": main.doc_no,
                "inbound_date": main.inbound_date.strftime("%Y-%m-%d"),
                "supplier": main.supplier.name if main.supplier else "",
                "total_amount": float(main.total_amount or 0),
                "handler": main.handler,
                "keeper": main.keeper,
                "detail_count": len(main.details)
            })
        
        return result

    @staticmethod
    def get_inbound_detail(db: Session, main_id: int) -> Dict:
        """获取入库单详情"""
        main = InboundDAO.get_by_id(db, main_id)
        if not main:
            return None
        
        details = []
        for d in main.details:
            details.append({
                "seq_no": d.seq_no,
                "category_id": d.category_id,
                "food_name": d.food_name,
                "spec": d.spec,
                "unit": d.unit,
                "quantity": float(d.quantity),
                "unit_price": float(d.unit_price),
                "amount": float(d.amount),
                "expiry_date": d.expiry_date.strftime("%Y-%m-%d") if d.expiry_date else ""
            })
        
        return {
            "id": main.id,
            "doc_no": main.doc_no,
            "inbound_date": main.inbound_date.strftime("%Y-%m-%d"),
            "canteen_id": main.canteen_id,
            "supplier_id": main.supplier_id,
            "supplier_name": main.supplier.name if main.supplier else "",
            "handler": main.handler,
            "keeper": main.keeper,
            "remark": main.remark,
            "total_amount": float(main.total_amount or 0),
            "details": details
        }

    @staticmethod
    def get_monthly_summary(db: Session, canteen_id: int, year: int, month: int) -> Dict:
        """获取月度入库汇总"""
        total_amount = InboundDAO.sum_amount(db, canteen_id, year, month)
        inbound_days = InboundDAO.count_days(db, canteen_id, year, month)
        
        return {
            "total_amount": float(total_amount),
            "inbound_days": inbound_days,
            "avg_daily": float(total_amount / inbound_days) if inbound_days > 0 else 0
        }

    @staticmethod
    def get_latest_price(db: Session, food_name: str, canteen_id: int) -> Optional[float]:
        """获取食材最近入库单价"""
        price = InboundDAO.get_latest_price(db, food_name, canteen_id)
        return float(price) if price else None
