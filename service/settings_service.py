# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 系统设置服务层
"""

from typing import Dict, Any
from sqlalchemy.orm import Session
from dao.settings_dao import SettingsDAO


class SettingsService:
    """系统设置服务"""

    @staticmethod
    def get(db: Session, key: str, default: Any = None) -> Any:
        """获取设置"""
        value = SettingsDAO.get(db, key)
        return value if value is not None else default

    @staticmethod
    def get_int(db: Session, key: str, default: int = 0) -> int:
        """获取整数设置"""
        return SettingsDAO.get_int(db, key, default)

    @staticmethod
    def get_float(db: Session, key: str, default: float = 0.0) -> float:
        """获取浮点数设置"""
        return SettingsDAO.get_float(db, key, default)

    @staticmethod
    def get_bool(db: Session, key: str, default: bool = False) -> bool:
        """获取布尔设置"""
        return SettingsDAO.get_bool(db, key, default)

    @staticmethod
    def save(db: Session, key: str, value: Any) -> None:
        """保存设置"""
        SettingsDAO.save(db, key, str(value))

    @staticmethod
    def get_all(db: Session) -> Dict[str, Any]:
        """获取所有设置"""
        return SettingsDAO.get_all(db)

    @staticmethod
    def get_meal_standard(db: Session) -> float:
        """获取餐标"""
        return SettingsService.get_float(db, "meal_standard", 15.0)

    @staticmethod
    def get_stock_alert_threshold(db: Session) -> int:
        """获取库存预警阈值"""
        return SettingsService.get_int(db, "stock_alert_threshold", 2)

    @staticmethod
    def get_expiry_alert_days(db: Session) -> int:
        """获取保质期临期预警天数"""
        return SettingsService.get_int(db, "expiry_alert_days", 90)

    @staticmethod
    def get_budget_alert_start_day(db: Session) -> int:
        """获取预算预警起始日"""
        return SettingsService.get_int(db, "budget_alert_start_day", 16)
