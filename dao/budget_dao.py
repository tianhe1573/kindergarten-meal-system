# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 预算数据访问层
"""

from typing import Optional
from decimal import Decimal
from sqlalchemy.orm import Session
from db.models import Budget


class BudgetDAO:
    """预算数据访问"""

    @staticmethod
    def get(db: Session, canteen_id: int, year: int, month: int) -> Optional[Budget]:
        """获取某月预算"""
        return db.query(Budget).filter(
            Budget.canteen_id == canteen_id,
            Budget.year == year,
            Budget.month == month
        ).first()

    @staticmethod
    def save(db: Session, canteen_id: int, year: int, month: int,
             meal_standard: Decimal, working_days: int, estimated_students: int) -> Budget:
        """保存预算"""
        total_budget = meal_standard * working_days * estimated_students

        budget = db.query(Budget).filter(
            Budget.canteen_id == canteen_id,
            Budget.year == year,
            Budget.month == month
        ).first()

        if budget:
            budget.meal_standard = meal_standard
            budget.working_days = working_days
            budget.estimated_students = estimated_students
            budget.total_budget = total_budget
        else:
            budget = Budget(
                canteen_id=canteen_id,
                year=year,
                month=month,
                meal_standard=meal_standard,
                working_days=working_days,
                estimated_students=estimated_students,
                total_budget=total_budget,
            )
            db.add(budget)

        db.commit()
        db.refresh(budget)
        return budget

    @staticmethod
    def set_budget(db: Session, canteen_id: int, year: int, month: int,
                   estimated_students: int, budget_amount: Decimal) -> Budget:
        """设置预算"""
        budget = db.query(Budget).filter(
            Budget.canteen_id == canteen_id,
            Budget.year == year,
            Budget.month == month
        ).first()

        if budget:
            budget.estimated_students = estimated_students
            budget.total_budget = budget_amount
        else:
            budget = Budget(
                canteen_id=canteen_id,
                year=year,
                month=month,
                estimated_students=estimated_students,
                total_budget=budget_amount
            )
            db.add(budget)

        db.commit()
        db.refresh(budget)
        return budget

    @staticmethod
    def get_all(db: Session, canteen_id: int = None, year: int = None) -> list:
        """获取预算列表"""
        query = db.query(Budget)
        if canteen_id:
            query = query.filter(Budget.canteen_id == canteen_id)
        if year:
            query = query.filter(Budget.year == year)
        return query.order_by(Budget.year.desc(), Budget.month.desc()).all()
