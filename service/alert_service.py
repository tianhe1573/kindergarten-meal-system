# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 预警服务层
"""

from typing import Dict, List, Any
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from dao.stock_dao import StockDAO
from dao.budget_dao import BudgetDAO
from dao.inbound_dao import InboundDAO
from service.settings_service import SettingsService


class AlertService:
    """预警服务"""

    @staticmethod
    def check_all(db: Session, canteen_id: int) -> Dict[str, List]:
        """检测所有预警"""
        return {
            "stock_low": AlertService.check_stock(db, canteen_id),
            "expiry": AlertService.check_expiry(db, canteen_id),
            "budget": AlertService.check_budget(db, canteen_id)
        }

    @staticmethod
    def check_stock(db: Session, canteen_id: int) -> List[Dict]:
        """库存不足预警：粮油/调味品类 ≤ 2"""
        low_stock = StockDAO.get_low_stock(db, canteen_id)
        alerts = []
        for item in low_stock:
            alerts.append({
                "food_name": item.food_name,
                "category_id": item.category_id,
                "current_stock": float(item.current_stock),
                "threshold": 2,  # 粮油/调味品类阈值固定为2
                "alert_type": "stock_low"
            })
        return alerts

    @staticmethod
    def check_expiry(db: Session, canteen_id: int) -> List[Dict]:
        """保质期临期预警：距保质期 ≤ 90天"""
        expiry_days = SettingsService.get_expiry_alert_days(db)
        near_expiry = StockDAO.get_near_expiry(db, canteen_id, expiry_days)
        alerts = []
        for item in near_expiry:
            days_left = (item.expiry_date - date.today()).days
            alerts.append({
                "food_name": item.food_name,
                "expiry_date": item.expiry_date.strftime("%Y-%m-%d"),
                "days_left": days_left,
                "alert_type": "expiry"
            })
        return alerts

    @staticmethod
    def is_vacation_period(db: Session) -> bool:
        """判断今天是否在暑假或寒假期间，寒假跨越年份（1-2月）"""
        from db.models import Settings
        today = date.today()
        today_tuple = (today.month, today.day)

        def to_tuple(md_str: str):
            parts = md_str.strip().split("-")
            return (int(parts[0]), int(parts[1])) if len(parts) == 2 else (0, 0)

        def in_range(today_t, start_t, end_t):
            if start_t <= end_t:
                return start_t <= today_t <= end_t
            else:
                # 跨月（如冬季1月-2月）
                return today_t >= start_t or today_t <= end_t

        rows = db.query(Settings).filter(
            Settings.key.in_([
                "summer_vacation_start", "summer_vacation_end",
                "winter_vacation_start", "winter_vacation_end"
            ])
        ).all()
        kv = {r.key: r.value for r in rows if r.value}

        sv = (
            to_tuple(kv.get("summer_vacation_start", "")),
            to_tuple(kv.get("summer_vacation_end", ""))
        )
        wv = (
            to_tuple(kv.get("winter_vacation_start", "")),
            to_tuple(kv.get("winter_vacation_end", ""))
        )

        return in_range(today_tuple, *sv) or in_range(today_tuple, *wv)

    @staticmethod
    def check_budget(db: Session, canteen_id: int) -> List[Dict]:
        """预算预警：后半月预测超支，暑假/寒假期间不预警"""
        today = date.today()

        # 暑假/寒假期间不触发预算预警
        if AlertService.is_vacation_period(db):
            return []

        # 预算预警起始日
        alert_start_day = SettingsService.get_budget_alert_start_day(db)

        # 不在预警期内
        if today.day < alert_start_day:
            return []

        year, month = today.year, today.month

        # 获取预算
        budget = BudgetDAO.get(db, canteen_id, year, month)
        if not budget:
            return []

        # 计算已用金额
        total_spent = InboundDAO.sum_amount(db, canteen_id, year, month)

        # 计算已录入天数
        recorded_days = InboundDAO.count_days(db, canteen_id, year, month)
        if recorded_days == 0:
            return []

        # 计算日均采购额
        daily_avg = float(total_spent) / recorded_days

        # 计算剩余工作日（简化：用总工作日 - 已过天数估算）
        working_days = getattr(budget, 'working_days', 30)
        remaining_days = working_days - today.day + 1

        # 预测月末总支出
        predicted_total = float(total_spent) + daily_avg * remaining_days

        alerts = []
        if predicted_total > float(budget.total_budget):
            alerts.append({
                "budget": float(budget.total_budget),
                "spent": float(total_spent),
                "predicted": predicted_total,
                "over_amount": predicted_total - float(budget.total_budget),
                "usage_percent": float(total_spent) / float(budget.total_budget) * 100,
                "alert_type": "budget_over"
            })

        return alerts
