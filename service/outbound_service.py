# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 出库服务层
"""

from typing import List, Optional, Dict, Any
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session

from dao.outbound_dao import OutboundDAO
from dao.inbound_dao import InboundDAO
from dao.stock_dao import StockDAO
from utils.doc_no_generator import DocNoGenerator


class OutboundService:
    """出库服务"""

    # 一键出库排除的类别
    ONE_CLICK_EXCLUDE_CATEGORIES = ['S05']  # 米面油不参与一键出库

    @staticmethod
    def create_outbound(db: Session, canteen_id: int, outbound_date: date,
                        details: List[Dict], created_by: str = None) -> Dict:
        """
        创建出库单
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            outbound_date: 出库日期
            details: 出库明细列表 [{"food_name": "白菜", "unit": "斤", 
                                   "quantity": 5, "unit_price": 2.5, "receiver": "张三"}]
            created_by: 创建人
            
        Returns:
            {"success": True, "doc_no": "CK-20260419-001", "total_amount": 50.00}
        """
        # 生成单据号
        doc_no = DocNoGenerator.generate_outbound_no(db, outbound_date, canteen_id)

        # 创建主表
        main = OutboundDAO.create_main(
            db, doc_no, outbound_date, canteen_id,
            source="manual",
            created_by=created_by
        )

        total_amount = Decimal('0')

        # 创建明细
        for i, detail in enumerate(details):
            quantity = Decimal(str(detail['quantity']))
            unit_price = Decimal(str(detail['unit_price']))
            amount = quantity * unit_price

            OutboundDAO.create_detail(
                db, main.id, detail['food_name'], detail['unit'],
                quantity, unit_price, amount,
                receiver=detail.get('receiver'),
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
    def one_click_outbound(db: Session, canteen_id: int, outbound_date: date,
                           attendance: int, created_by: str = None) -> Dict:
        """
        一键出库：根据当日出勤人数，自动生成出库单
        排除粮油类(S05)和调味品类(S06)
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            outbound_date: 出库日期
            attendance: 当日出勤人数
            created_by: 创建人
            
        Returns:
            {"success": True, "doc_no": "CK-20260419-001", "details": [...]}
        """
        # 生成单据号
        doc_no = DocNoGenerator.generate_outbound_no(db, outbound_date, canteen_id)

        # 创建主表
        main = OutboundDAO.create_main(
            db, doc_no, outbound_date, canteen_id,
            source="one_click",
            created_by=created_by
        )

        total_amount = Decimal('0')
        details_created = []

        # 获取当日入库的非粮油/调味品食材
        inbound_list = InboundDAO.get_by_date(db, outbound_date, canteen_id)

        # 按食材分组汇总（同一食材可能多次入库）
        food_summary = {}
        for inbound in inbound_list:
            for detail in inbound.details:
                if detail.category_id in OutboundService.ONE_CLICK_EXCLUDE_CATEGORIES:
                    continue

                key = (detail.food_name, detail.unit)
                if key not in food_summary:
                    food_summary[key] = {
                        'quantity': Decimal('0'),
                        'unit_price': detail.unit_price,
                        'category_id': detail.category_id
                    }
                food_summary[key]['quantity'] += detail.quantity

        # 计算人均分配量（根据出勤人数）
        # 简化逻辑：假设每种食材人均消耗固定比例
        # 实际业务应根据食材特性和历史消耗数据调整
        for (food_name, unit), info in food_summary.items():
            # 按出勤人数平均分配，保留一定余量
            if attendance > 0:
                # 人均分配量 = 总入库量 / 出勤人数 * 调整系数(0.8)
                per_person = info['quantity'] / Decimal(str(attendance))
                quantity = per_person * Decimal(str(attendance)) * Decimal('0.9')  # 90%消耗率
            else:
                quantity = info['quantity']

            quantity = min(quantity, info['quantity'])  # 不超过入库量

            if quantity > 0:
                unit_price = info['unit_price']
                amount = quantity * unit_price

                OutboundDAO.create_detail(
                    db, main.id, food_name, unit,
                    quantity, unit_price, amount,
                    seq_no=len(details_created) + 1
                )

                details_created.append({
                    "food_name": food_name,
                    "unit": unit,
                    "quantity": float(quantity),
                    "unit_price": float(unit_price),
                    "amount": float(amount)
                })

                total_amount += amount

        main.total_amount = total_amount
        db.commit()

        return {
            "success": True,
            "doc_no": doc_no,
            "main_id": main.id,
            "total_amount": float(total_amount),
            "details": details_created
        }

    @staticmethod
    def get_outbound_list(db: Session, canteen_id: int, year: int = None,
                          month: int = None, food_name: str = None,
                          receiver: str = None, limit: int = 100,
                          offset: int = 0) -> List[Dict]:
        """获取出库单列表"""
        mains = OutboundDAO.query(
            db, canteen_id, year, month, None, food_name, receiver,
            limit, offset
        )

        result = []
        for main in mains:
            result.append({
                "id": main.id,
                "doc_no": main.doc_no,
                "outbound_date": main.outbound_date.strftime("%Y-%m-%d"),
                "source": main.source,
                "total_amount": float(main.total_amount or 0),
                "detail_count": len(main.details)
            })

        return result

    @staticmethod
    def get_outbound_detail(db: Session, main_id: int) -> Dict:
        """获取出库单详情"""
        main = OutboundDAO.get_by_id(db, main_id)
        if not main:
            return None

        details = []
        for d in main.details:
            details.append({
                "seq_no": d.seq_no,
                "food_name": d.food_name,
                "unit": d.unit,
                "quantity": float(d.quantity),
                "unit_price": float(d.unit_price),
                "amount": float(d.amount),
                "receiver": d.receiver
            })

        return {
            "id": main.id,
            "doc_no": main.doc_no,
            "outbound_date": main.outbound_date.strftime("%Y-%m-%d"),
            "canteen_id": main.canteen_id,
            "source": main.source,
            "total_amount": float(main.total_amount or 0),
            "details": details
        }

    @staticmethod
    def get_monthly_summary(db: Session, canteen_id: int, year: int, month: int) -> Dict:
        """获取月度出库汇总"""
        total_amount = OutboundDAO.sum_amount(db, canteen_id, year, month)

        return {
            "total_amount": float(total_amount)
        }

    @staticmethod
    def delete_outbound(db: Session, main_id: int) -> Dict:
        """
        删除出库单
        
        Args:
            db: 数据库会话
            main_id: 出库单ID
            
        Returns:
            {"success": True, "message": "删除成功"}
        """
        main = OutboundDAO.get_by_id(db, main_id)
        if not main:
            return {"success": False, "message": "出库单不存在"}

        success = OutboundDAO.delete_by_id(db, main_id)
        if success:
            return {"success": True, "message": "删除成功"}
        return {"success": False, "message": "删除失败"}
