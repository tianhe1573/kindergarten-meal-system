# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 全局配置
"""

import os

# 项目根目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 数据库配置
DATABASE_PATH = os.path.join(BASE_DIR, "data", "kms.db")
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# 报表存放路径
REPORT_DIR = os.path.join(BASE_DIR, "reports")
DAILY_REPORT_DIR = os.path.join(REPORT_DIR, "daily")
WEEKLY_REPORT_DIR = os.path.join(REPORT_DIR, "weekly")
MONTHLY_REPORT_DIR = os.path.join(REPORT_DIR, "monthly")

# 模板路径
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

# 餐标（元/人/天）
MEAL_STANDARD = 15.0

# 库存预警阈值
STOCK_ALERT_THRESHOLD = 2

# 保质期临期预警天数（3个月）
EXPIRY_ALERT_DAYS = 90

# 预算预警起始日
BUDGET_ALERT_START_DAY = 16

# 默认设置
DEFAULT_SETTINGS = {
    "kindergarten_name": "雄安容和悦容幼儿园",
    "meal_standard": MEAL_STANDARD,
    "stock_alert_threshold": STOCK_ALERT_THRESHOLD,
    "expiry_alert_days": EXPIRY_ALERT_DAYS,
    "budget_alert_start_day": BUDGET_ALERT_START_DAY,
    "weekly_report_enabled": True,
    "weekly_report_day": "fri",
    "weekly_report_time": "12:00",
    "report_save_path": REPORT_DIR,
}

# 食材类别初始数据（已移除，首次启动不再自动初始化）
# 食材分类由用户手动录入，或通过导入旧台账自动分析创建

# 食堂初始数据
CANTEEN_INIT_DATA = [
    ("幼儿食堂",),
    ("教师食堂",),
]

# 默认管理员账号（从环境变量读取，默认值仅用于首次部署）
DEFAULT_ADMIN = {
    "account": os.environ.get("KMS_ADMIN_ACCOUNT", "admin"),
    "password": os.environ.get("KMS_ADMIN_PASSWORD", ""),  # 首次部署需要设置
    "role": "admin",
}

# Streamlit 配置
STREAMLIT_CONFIG = {
    "page_title": "小苹果幼儿园食堂管理系统",
    "page_icon": "🍎",
    "layout": "wide",
    "initial_sidebar_state": "expanded",
}
