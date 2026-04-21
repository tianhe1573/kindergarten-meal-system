# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - Service 层初始化
"""

from service.auth_service import AuthService
from service.canteen_service import CanteenService
from service.inbound_service import InboundService
from service.outbound_service import OutboundService
from service.stock_service import StockService
from service.budget_service import BudgetService
from service.alert_service import AlertService
from service.supplier_service import SupplierService
from service.staff_service import StaffService
from service.food_service import FoodService
from service.settings_service import SettingsService

__all__ = [
    "AuthService", "CanteenService", "InboundService", "OutboundService",
    "StockService", "BudgetService", "AlertService",
    "SupplierService", "StaffService", "FoodService",
    "SettingsService"
]
