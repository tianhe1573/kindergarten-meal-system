# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 数据访问层初始化
"""

from dao.auth_dao import AuthDAO
from dao.canteen_dao import CanteenDAO
from dao.category_dao import CategoryDAO
from dao.food_dao import FoodDAO
from dao.supplier_dao import SupplierDAO
from dao.staff_dao import StaffDAO
from dao.user_dao import UserDAO
from dao.inbound_dao import InboundDAO
from dao.outbound_dao import OutboundDAO
from dao.stock_dao import StockDAO
from dao.budget_dao import BudgetDAO
from dao.settings_dao import SettingsDAO
from dao.imported_file_dao import ImportedFileDAO

__all__ = [
    "AuthDAO", "CanteenDAO", "CategoryDAO", "FoodDAO",
    "SupplierDAO", "StaffDAO", "UserDAO",
    "InboundDAO", "OutboundDAO", "StockDAO", "BudgetDAO",
    "SettingsDAO", "ImportedFileDAO"
]
