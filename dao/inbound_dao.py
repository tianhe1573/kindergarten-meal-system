# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 入库数据访问层
"""

from typing import List, Optional, Dict, Any
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from db.models import InboundMain, InboundDetail


class InboundDAO:
    """入库数据访问"""

    @staticmethod
    def get_max_seq(db: Session, inbound_date: date, canteen_id: int) -> int:
        """获取某日某食堂入库单最大序号"""
        date_str = inbound_date.strftime("%Y%m%d")
        prefix = f"RK-{date_str}"
        result = db.query(func.max(InboundMain.doc_no)).filter(
            InboundMain.doc_no.like(f"{prefix}%"),
            InboundMain.canteen_id == canteen_id
        ).scalar()
        if result:
            try:
                return int(result.split("-")[-1])
            except:
                return 0
        return 0

    @staticmethod
    def create_main(db: Session, doc_no: str, inbound_date: date, canteen_id: int,
                    supplier_id: int = None, handler: str = None, keeper: str = None,
                    remark: str = None, source: str = "manual",
                    created_by: str = None) -> InboundMain:
        """创建入库主表"""
        main = InboundMain(
            doc_no=doc_no,
            inbound_date=inbound_date,
            canteen_id=canteen_id,
            supplier_id=supplier_id,
            handler=handler,
            keeper=keeper,
            remark=remark,
            source=source,
            created_by=created_by
        )
        db.add(main)
        db.flush()  # 获取ID
        return main

    @staticmethod
    def create_detail(db: Session, main_id: int, category_id: str, food_name: str,
                      unit: str, quantity: Decimal, unit_price: Decimal,
                      amount: Decimal, spec: str = None, expiry_date: date = None,
                      storage_location: str = None, seq_no: int = None) -> InboundDetail:
        """创建入库明细"""
        detail = InboundDetail(
            main_id=main_id,
            category_id=category_id,
            food_name=food_name,
            spec=spec,
            unit=unit,
            quantity=quantity,
            unit_price=unit_price,
            amount=amount,
            expiry_date=expiry_date,
            storage_location=storage_location,
            seq_no=seq_no
        )
        db.add(detail)
        return detail

    @staticmethod
    def get_by_id(db: Session, main_id: int) -> Optional[InboundMain]:
        """根据ID获取入库单"""
        return db.query(InboundMain).filter(InboundMain.id == main_id).first()

    @staticmethod
    def get_by_doc_no(db: Session, doc_no: str) -> Optional[InboundMain]:
        """根据单据号获取入库单"""
        return db.query(InboundMain).filter(InboundMain.doc_no == doc_no).first()

    @staticmethod
    def get_by_date(db: Session, inbound_date: date, canteen_id: int = None) -> List[InboundMain]:
        """根据日期获取入库单列表"""
        query = db.query(InboundMain).filter(InboundMain.inbound_date == inbound_date)
        if canteen_id:
            query = query.filter(InboundMain.canteen_id == canteen_id)
        return query.all()

    @staticmethod
    def get_by_month(db: Session, year: int, month: int = None, canteen_id: int = None) -> List[InboundMain]:
        """根据年月获取入库单列表"""
        query = db.query(InboundMain).filter(extract('year', InboundMain.inbound_date) == year)
        if month:
            query = query.filter(extract('month', InboundMain.inbound_date) == month)
        if canteen_id:
            query = query.filter(InboundMain.canteen_id == canteen_id)
        return query.order_by(InboundMain.inbound_date.desc()).all()

    @staticmethod
    def query(db: Session, canteen_id: int = None, year: int = None, month: int = None,
              category_id: str = None, supplier_id: int = None, food_name: str = None,
              limit: int = 100, offset: int = 0) -> List[InboundMain]:
        """查询入库记录"""
        query = db.query(InboundMain)

        if canteen_id:
            query = query.filter(InboundMain.canteen_id == canteen_id)
        if year:
            query = query.filter(extract('year', InboundMain.inbound_date) == year)
        if month:
            query = query.filter(extract('month', InboundMain.inbound_date) == month)
        if supplier_id:
            query = query.filter(InboundMain.supplier_id == supplier_id)

        # 关联明细表过滤
        if category_id or food_name:
            query = query.join(InboundDetail)
            if category_id:
                query = query.filter(InboundDetail.category_id == category_id)
            if food_name:
                query = query.filter(InboundDetail.food_name.contains(food_name))

        return query.order_by(InboundMain.inbound_date.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def sum_amount(db: Session, canteen_id: int, year: int, month: int) -> Decimal:
        """统计某月入库总金额"""
        result = db.query(func.sum(InboundDetail.amount)).join(InboundMain).filter(
            InboundMain.canteen_id == canteen_id,
            extract('year', InboundMain.inbound_date) == year,
            extract('month', InboundMain.inbound_date) == month
        ).scalar()
        return Decimal(str(result or 0))

    @staticmethod
    def count_days(db: Session, canteen_id: int, year: int, month: int) -> int:
        """统计某月入库天数"""
        return db.query(func.count(func.distinct(InboundMain.inbound_date))).filter(
            InboundMain.canteen_id == canteen_id,
            extract('year', InboundMain.inbound_date) == year,
            extract('month', InboundMain.inbound_date) == month
        ).scalar() or 0

    @staticmethod
    def get_food_inbound_sum(db: Session, food_name: str, canteen_id: int,
                              year: int, month: int) -> Dict[str, Decimal]:
        """统计某食材某月入库总量和金额"""
        result = db.query(
            func.sum(InboundDetail.quantity).label('total_qty'),
            func.sum(InboundDetail.amount).label('total_amt')
        ).join(InboundMain).filter(
            InboundMain.canteen_id == canteen_id,
            InboundDetail.food_name == food_name,
            extract('year', InboundMain.inbound_date) == year,
            extract('month', InboundMain.inbound_date) == month
        ).first()

        return {
            'quantity': Decimal(str(result.total_qty or 0)),
            'amount': Decimal(str(result.total_amt or 0))
        }

    @staticmethod
    def get_latest_price(db: Session, food_name: str, canteen_id: int) -> Optional[Decimal]:
        """获取某食材最近入库单价"""
        result = db.query(InboundDetail).join(InboundMain).filter(
            InboundMain.canteen_id == canteen_id,
            InboundDetail.food_name == food_name
        ).order_by(InboundMain.inbound_date.desc()).first()

        if result:
            return result.unit_price
        return None

    @staticmethod
    def update_total_amount(db: Session, main_id: int) -> None:
        """更新入库主表总金额"""
        total = db.query(func.sum(InboundDetail.amount)).filter(
            InboundDetail.main_id == main_id
        ).scalar() or 0
        main = db.query(InboundMain).filter(InboundMain.id == main_id).first()
        if main:
            main.total_amount = total
            db.commit()
