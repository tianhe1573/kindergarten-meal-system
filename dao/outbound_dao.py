# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 出库数据访问层
"""

from typing import List, Optional, Dict, Any
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from db.models import OutboundMain, OutboundDetail


class OutboundDAO:
    """出库数据访问"""

    @staticmethod
    def get_max_seq(db: Session, outbound_date: date, canteen_id: int) -> int:
        """获取某日某食堂出库单最大序号"""
        date_str = outbound_date.strftime("%Y%m%d")
        prefix = f"CK-{date_str}"
        result = db.query(func.max(OutboundMain.doc_no)).filter(
            OutboundMain.doc_no.like(f"{prefix}%"),
            OutboundMain.canteen_id == canteen_id
        ).scalar()
        if result:
            try:
                return int(result.split("-")[-1])
            except:
                return 0
        return 0

    @staticmethod
    def create_main(db: Session, doc_no: str, outbound_date: date, canteen_id: int,
                    source: str = "manual", created_by: str = None) -> OutboundMain:
        """创建出库主表"""
        main = OutboundMain(
            doc_no=doc_no,
            outbound_date=outbound_date,
            canteen_id=canteen_id,
            source=source,
            created_by=created_by,
            total_amount=Decimal('0')
        )
        db.add(main)
        db.flush()
        return main

    @staticmethod
    def create_detail(db: Session, main_id: int, food_name: str, unit: str,
                      quantity: Decimal, unit_price: Decimal, amount: Decimal,
                      receiver: str = None, seq_no: int = None) -> OutboundDetail:
        """创建出库明细"""
        detail = OutboundDetail(
            main_id=main_id,
            food_name=food_name,
            unit=unit,
            quantity=quantity,
            unit_price=unit_price,
            amount=amount,
            receiver=receiver,
            seq_no=seq_no
        )
        db.add(detail)
        return detail

    @staticmethod
    def get_by_id(db: Session, main_id: int) -> Optional[OutboundMain]:
        """根据ID获取出库单"""
        return db.query(OutboundMain).filter(OutboundMain.id == main_id).first()

    @staticmethod
    def get_by_doc_no(db: Session, doc_no: str) -> Optional[OutboundMain]:
        """根据单据号获取出库单"""
        return db.query(OutboundMain).filter(OutboundMain.doc_no == doc_no).first()

    @staticmethod
    def get_by_date(db: Session, outbound_date: date, canteen_id: int = None) -> List[OutboundMain]:
        """根据日期获取出库单列表"""
        query = db.query(OutboundMain).filter(OutboundMain.outbound_date == outbound_date)
        if canteen_id:
            query = query.filter(OutboundMain.canteen_id == canteen_id)
        return query.all()

    @staticmethod
    def get_by_month(db: Session, year: int, month: int = None, canteen_id: int = None) -> List[OutboundMain]:
        """根据年月获取出库单列表"""
        query = db.query(OutboundMain).filter(extract('year', OutboundMain.outbound_date) == year)
        if month:
            query = query.filter(extract('month', OutboundMain.outbound_date) == month)
        if canteen_id:
            query = query.filter(OutboundMain.canteen_id == canteen_id)
        return query.order_by(OutboundMain.outbound_date.desc()).all()

    @staticmethod
    def query(db: Session, canteen_id: int = None, year: int = None, month: int = None,
              category_id: str = None, food_name: str = None, receiver: str = None,
              limit: int = 100, offset: int = 0) -> List[OutboundMain]:
        """查询出库记录"""
        query = db.query(OutboundMain)

        if canteen_id:
            query = query.filter(OutboundMain.canteen_id == canteen_id)
        if year:
            query = query.filter(extract('year', OutboundMain.outbound_date) == year)
        if month:
            query = query.filter(extract('month', OutboundMain.outbound_date) == month)

        if category_id or food_name or receiver:
            query = query.join(OutboundDetail)
            if food_name:
                query = query.filter(OutboundDetail.food_name.contains(food_name))
            if receiver:
                query = query.filter(OutboundDetail.receiver == receiver)

        return query.order_by(OutboundMain.outbound_date.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def sum_amount(db: Session, canteen_id: int, year: int, month: int) -> Decimal:
        """统计某月出库总金额"""
        result = db.query(func.sum(OutboundDetail.amount)).join(OutboundMain).filter(
            OutboundMain.canteen_id == canteen_id,
            extract('year', OutboundMain.outbound_date) == year,
            extract('month', OutboundMain.outbound_date) == month
        ).scalar()
        return Decimal(str(result or 0))

    @staticmethod
    def get_food_outbound_sum(db: Session, food_name: str, canteen_id: int,
                               year: int, month: int) -> Dict[str, Decimal]:
        """统计某食材某月出库总量和金额"""
        result = db.query(
            func.sum(OutboundDetail.quantity).label('total_qty'),
            func.sum(OutboundDetail.amount).label('total_amt')
        ).join(OutboundMain).filter(
            OutboundMain.canteen_id == canteen_id,
            OutboundDetail.food_name == food_name,
            extract('year', OutboundMain.outbound_date) == year,
            extract('month', OutboundMain.outbound_date) == month
        ).first()

        return {
            'quantity': Decimal(str(result.total_qty or 0)),
            'amount': Decimal(str(result.total_amt or 0))
        }

    @staticmethod
    def update_total_amount(db: Session, main_id: int) -> None:
        """更新出库主表总金额"""
        total = db.query(func.sum(OutboundDetail.amount)).filter(
            OutboundDetail.main_id == main_id
        ).scalar() or 0
        main = db.query(OutboundMain).filter(OutboundMain.id == main_id).first()
        if main:
            main.total_amount = total
            db.commit()

    @staticmethod
    def delete_by_id(db: Session, main_id: int) -> bool:
        """删除出库单（连同明细）"""
        # 先删除明细
        db.query(OutboundDetail).filter(OutboundDetail.main_id == main_id).delete()
        # 再删除主表
        main = db.query(OutboundMain).filter(OutboundMain.id == main_id).first()
        if main:
            db.delete(main)
            db.commit()
            return True
        return False
