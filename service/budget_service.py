# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 预算服务层
"""

from typing import List, Optional, Dict, Any
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func, extract

from dao.budget_dao import BudgetDAO
from dao.inbound_dao import InboundDAO
from config import MEAL_STANDARD


class BudgetService:
    """预算服务"""

    @staticmethod
    def set_monthly_budget(db: Session, canteen_id: int, year: int, month: int,
                           estimated_students: int, created_by: str = None) -> Dict:
        """
        设置月度预算
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            year: 年份
            month: 月份
            estimated_students: 预估就餐人次
            created_by: 创建人
            
        Returns:
            {"success": True, "budget": 45000.00, "daily_budget": 1500.00}
        """
        # 计算预算
        # 月度预算 = 预估人次 × 餐标(15元/人/天)
        budget_amount = Decimal(str(estimated_students)) * Decimal(str(MEAL_STANDARD))
        
        BudgetDAO.set_budget(db, canteen_id, year, month, estimated_students, budget_amount)
        
        days_in_month = BudgetService._get_days_in_month(year, month)
        daily_budget = budget_amount / days_in_month
        
        return {
            "success": True,
            "budget": float(budget_amount),
            "estimated_students": estimated_students,
            "daily_budget": float(daily_budget),
            "meal_standard": MEAL_STANDARD
        }

    @staticmethod
    def get_budget_status(db: Session, canteen_id: int, year: int, month: int) -> Dict:
        """
        获取预算执行状态
        
        Args:
            db: 数据库会话
            canteen_id: 食堂ID
            year: 年份
            month: 月份
            
        Returns:
            预算执行状态
        """
        budget = BudgetDAO.get(db, canteen_id, year, month)
        
        if not budget:
            return {
                "has_budget": False,
                "message": "未设置月度预算"
            }
        
        # 获取实际支出
        actual_spending = InboundDAO.sum_amount(db, canteen_id, year, month)
        
        # 获取已过天数
        today = date.today()
        if today.year == year and today.month == month:
            days_passed = today.day
        elif (year, month) < (today.year, today.month):
            days_passed = BudgetService._get_days_in_month(year, month)
        else:
            days_passed = 0
        
        # 计算执行率
        execution_rate = float(actual_spending / budget.total_budget * 100) if budget.total_budget and budget.total_budget > 0 else 0
        
        # 计算预算预警
        days_in_month = BudgetService._get_days_in_month(year, month)
        expected_rate = days_passed / days_in_month * 100
        
        # 预警逻辑：仅在下半月激活
        warning = None
        if days_passed > days_in_month / 2:
            if execution_rate > expected_rate:
                warning = f"支出进度({execution_rate:.1f}%)超过时间进度({expected_rate:.1f}%)"
        
        return {
            "has_budget": True,
            "budget": float(budget.total_budget),
            "estimated_students": budget.estimated_students,
            "actual_spending": float(actual_spending),
            "remaining": float(budget.total_budget - actual_spending),
            "execution_rate": round(execution_rate, 1),
            "days_passed": days_passed,
            "days_in_month": days_in_month,
            "expected_rate": round(expected_rate, 1),
            "warning": warning
        }

    @staticmethod
    def get_budget_alert(db: Session, canteen_id: int, year: int, month: int) -> Optional[Dict]:
        """
        获取预算预警信息
        
        Returns:
            预警信息，无预警返回None
        """
        status = BudgetService.get_budget_status(db, canteen_id, year, month)
        
        if not status.get("has_budget"):
            return None
        
        today = date.today()
        days_in_month = status["days_in_month"]
        days_passed = status["days_passed"]
        
        # 仅在下半月预警
        if days_passed <= days_in_month / 2:
            return None
        
        execution_rate = status["execution_rate"]
        expected_rate = status["expected_rate"]
        
        if execution_rate > expected_rate + 10:
            return {
                "level": "danger",
                "message": f"预算超支风险：支出进度{execution_rate:.1f}%，时间进度{expected_rate:.1f}%"
            }
        elif execution_rate > expected_rate:
            return {
                "level": "warning",
                "message": f"预算预警：支出进度{execution_rate:.1f}%，时间进度{expected_rate:.1f}%"
            }
        
        return None

    @staticmethod
    def _get_days_in_month(year: int, month: int) -> int:
        """获取某月天数"""
        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)
        
        return (next_month - date(year, month, 1)).days

    @staticmethod
    def get_monthly_report(db: Session, canteen_id: int, year: int, month: int) -> Dict:
        """
        生成月度预算报告
        
        Returns:
            月度预算报告
        """
        status = BudgetService.get_budget_status(db, canteen_id, year, month)
        
        if not status.get("has_budget"):
            return {"error": "未设置月度预算"}
        
        return {
            "year": year,
            "month": month,
            "budget": status["budget"],
            "estimated_students": status["estimated_students"],
            "actual_spending": status["actual_spending"],
            "remaining": status["remaining"],
            "execution_rate": status["execution_rate"],
            "per_capita_spending": round(status["actual_spending"] / status["estimated_students"], 2) if status["estimated_students"] > 0 else 0,
            "meal_standard": MEAL_STANDARD,
            "budget_variance": status["remaining"],
            "warning": status.get("warning")
        }
