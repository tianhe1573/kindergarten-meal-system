# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 库存数据访问层
"""

from typing import List, Optional, Dict, Any
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func, extract, and_
from db.models import StockSnapshot, InboundMain, InboundDetail, OutboundMain, OutboundDetail, Food, Category


class StockDAO:
    """库存数据访问"""

    @staticmethod
    def get_snapshot(db: Session, canteen_id: int, food_name: str, year: int, month: int
                     ) -> Optional[StockSnapshot]:
        """获取库存快照"""
        return db.query(StockSnapshot).filter(
            StockSnapshot.canteen_id == canteen_id,
            StockSnapshot.food_name == food_name,
            StockSnapshot.year == year,
            StockSnapshot.month == month
        ).first()

    @staticmethod
    def get_all_snapshots(db: Session, canteen_id: int, year: int, month: int,
                          snapshot_type: str = "monthly") -> List[StockSnapshot]:
        """获取某月所有库存快照"""
        return db.query(StockSnapshot).filter(
            StockSnapshot.canteen_id == canteen_id,
            StockSnapshot.year == year,
            StockSnapshot.month == month,
            StockSnapshot.snapshot_type == snapshot_type
        ).all()

    @staticmethod
    def create_snapshot(db: Session, canteen_id: int, food_name: str, category_id: str,
                        year: int, month: int, initial_stock: Decimal,
                        total_inbound: Decimal, total_outbound: Decimal,
                        current_stock: Decimal, reference_price: Decimal,
                        stock_value: Decimal, snapshot_type: str = "monthly") -> StockSnapshot:
        """创建或更新库存快照"""
        # 检查是否已存在，存在则更新
        existing = db.query(StockSnapshot).filter(
            StockSnapshot.canteen_id == canteen_id,
            StockSnapshot.food_name == food_name,
            StockSnapshot.year == year,
            StockSnapshot.month == month
        ).first()

        if existing:
            existing.initial_stock = initial_stock
            existing.total_inbound = total_inbound
            existing.total_outbound = total_outbound
            existing.current_stock = current_stock
            existing.reference_price = reference_price
            existing.stock_value = stock_value
            existing.snapshot_type = snapshot_type
            db.commit()
            return existing

        snapshot = StockSnapshot(
            canteen_id=canteen_id,
            food_name=food_name,
            category_id=category_id,
            year=year,
            month=month,
            initial_stock=initial_stock,
            total_inbound=total_inbound,
            total_outbound=total_outbound,
            current_stock=current_stock,
            reference_price=reference_price,
            stock_value=stock_value,
            snapshot_type=snapshot_type
        )
        db.add(snapshot)
        db.commit()
        return snapshot

    @staticmethod
    def set_initial_stock(db: Session, canteen_id: int, food_name: str, category_id: str,
                          year: int, month: int, initial_stock: Decimal) -> StockSnapshot:
        """手动设置期初库存"""
        snapshot = StockDAO.get_snapshot(db, canteen_id, food_name, year, month)
        if snapshot:
            snapshot.initial_stock = initial_stock
            snapshot.current_stock = initial_stock + snapshot.total_inbound - snapshot.total_outbound
            snapshot.stock_value = snapshot.current_stock * snapshot.reference_price
            db.commit()
        else:
            snapshot = StockSnapshot(
                canteen_id=canteen_id,
                food_name=food_name,
                category_id=category_id,
                year=year,
                month=month,
                initial_stock=initial_stock,
                total_inbound=Decimal('0'),
                total_outbound=Decimal('0'),
                current_stock=initial_stock,
                reference_price=Decimal('0'),
                stock_value=Decimal('0'),
                snapshot_type="manual"
            )
            db.add(snapshot)
            db.commit()
        return snapshot

    @staticmethod
    def get_prev_month_stock(db: Session, canteen_id: int, food_name: str,
                              year: int, month: int) -> Decimal:
        """获取上月末库存（自动继承）"""
        prev_year = year if month > 1 else year - 1
        prev_month = month - 1 if month > 1 else 12

        snapshot = StockDAO.get_snapshot(db, canteen_id, food_name, prev_year, prev_month)
        if snapshot:
            return snapshot.current_stock
        return Decimal('0')

    @staticmethod
    def get_all_foods_with_stock(db: Session, canteen_id: int, year: int, month: int
                                  ) -> List[Dict[str, Any]]:
        """获取所有食材及当前库存
        如果没有当月快照，则从所有历史入库/出库记录汇总计算（即累计库存）。
        """
        # 获取本月快照
        snapshots = db.query(StockSnapshot).filter(
            StockSnapshot.canteen_id == canteen_id,
            StockSnapshot.year == year,
            StockSnapshot.month == month
        ).all()

        # 如果没有快照，从所有历史入库记录汇总计算（累计库存）
        if not snapshots:
            # 从入库记录获取所有食材及其分类
            foods = db.query(InboundDetail.food_name, InboundDetail.category_id).join(
                InboundMain
            ).filter(
                InboundMain.canteen_id == canteen_id
            ).distinct().all()

            for food_name, category_id in foods:
                # 计算所有历史入库总量（不限定月份）
                inbound_sum = db.query(func.sum(InboundDetail.quantity)).join(
                    InboundMain
                ).filter(
                    InboundMain.canteen_id == canteen_id,
                    InboundDetail.food_name == food_name
                ).scalar() or Decimal('0')

                # 计算所有历史出库总量（不限定月份）
                outbound_sum = db.query(func.sum(OutboundDetail.quantity)).join(
                    OutboundMain
                ).filter(
                    OutboundMain.canteen_id == canteen_id,
                    OutboundDetail.food_name == food_name
                ).scalar() or Decimal('0')

                # 上月末库存（首次导入为0）
                prev_stock = StockDAO.get_prev_month_stock(db, canteen_id, food_name, year, month)

                # 获取最近入库单价
                latest_price = db.query(InboundDetail.unit_price).join(InboundMain).filter(
                    InboundMain.canteen_id == canteen_id,
                    InboundDetail.food_name == food_name
                ).order_by(InboundMain.inbound_date.desc()).first()
                reference_price = latest_price[0] if latest_price else Decimal('0')

                current_stock = Decimal(str(prev_stock)) + inbound_sum - outbound_sum
                stock_value = current_stock * Decimal(str(reference_price))

                StockDAO.create_snapshot(
                    db, canteen_id, food_name, category_id, year, month,
                    prev_stock,
                    inbound_sum,
                    outbound_sum,
                    current_stock,
                    Decimal(str(reference_price)),
                    stock_value
                )

            db.commit()
            snapshots = StockDAO.get_all_snapshots(db, canteen_id, year, month)

        return snapshots

    @staticmethod
    def get_low_stock(db: Session, canteen_id: int) -> List[Dict[str, Any]]:
        """获取库存不足的食材（粮油/调味品类 ≤ 2）"""
        today = date.today()
        year, month = today.year, today.month

        # 更新库存快照
        StockDAO.get_all_foods_with_stock(db, canteen_id, year, month)

        # 查询需要预警的类别
        alert_categories = ['S05']  # 米面油（阈值=2）

        low_stock = db.query(StockSnapshot).join(
            Category, StockSnapshot.category_id == Category.id
        ).filter(
            StockSnapshot.canteen_id == canteen_id,
            StockSnapshot.category_id.in_(alert_categories),
            StockSnapshot.current_stock <= Category.alert_threshold
        ).all()

        return low_stock

    @staticmethod
    def get_near_expiry(db: Session, canteen_id: int, days: int = 90) -> List[Dict[str, Any]]:
        """获取保质期临期的食材"""
        from datetime import timedelta
        alert_date = date.today() + timedelta(days=days)

        near_expiry = db.query(InboundDetail).join(InboundMain).filter(
            InboundMain.canteen_id == canteen_id,
            InboundDetail.expiry_date.isnot(None),
            InboundDetail.expiry_date <= alert_date,
            InboundDetail.expiry_date >= date.today()
        ).order_by(InboundDetail.expiry_date).all()

        return near_expiry
