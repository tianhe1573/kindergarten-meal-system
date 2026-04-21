# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 数据库模型定义
使用 SQLAlchemy ORM
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, Float, Numeric, Boolean, Date, DateTime,
    ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Canteen(Base):
    """食堂表"""
    __tablename__ = "canteen"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False, unique=True, comment="食堂名称")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")


class Category(Base):
    """食材类别表"""
    __tablename__ = "category"

    id = Column(String(4), primary_key=True, comment="类别编号 S01-S06")
    name = Column(String(20), nullable=False, comment="类别名称")
    alert_threshold = Column(Integer, default=0, comment="库存预警阈值")
    unit_examples = Column(String(50), comment="单位示例")


class Food(Base):
    """食材名称库"""
    __tablename__ = "food"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False, unique=True, comment="食材名称")
    category_id = Column(String(4), ForeignKey("category.id"), nullable=True, comment="所属类别（NULL=未分类）")
    default_unit = Column(String(10), comment="默认单位")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    # ORM关系
    category = relationship("Category", lazy="joined")

    __table_args__ = (
        Index("ix_food_name", "name"),
    )


class Supplier(Base):
    """供应商表"""
    __tablename__ = "supplier"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True, comment="供应商名称")
    phone = Column(String(20), comment="联系电话")
    address = Column(String(200), comment="联系地址")
    status = Column(String(10), default="active", comment="状态：active/historical")
    effective_from = Column(Date, comment="生效起始月")
    effective_to = Column(Date, nullable=True, comment="生效结束月（NULL=当前有效）")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")


class SupplierChangeLog(Base):
    """供应商变更记录"""
    __tablename__ = "supplier_change_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    change_date = Column(Date, nullable=False, comment="变更日期")
    old_supplier_id = Column(Integer, ForeignKey("supplier.id"), comment="旧供应商")
    new_supplier_id = Column(Integer, ForeignKey("supplier.id"), comment="新供应商")
    reason = Column(String(200), comment="变更原因")
    operator = Column(String(50), comment="操作人")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")


class Staff(Base):
    """人员名单表"""
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(30), nullable=False, comment="姓名")
    role = Column(String(20), nullable=False, comment="角色：receiver/agent/keeper")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    __table_args__ = (
        UniqueConstraint("name", "role", name="uq_staff_name_role"),
    )


class User(Base):
    """系统账号表"""
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    account = Column(String(50), nullable=False, unique=True, comment="登录账号")
    password_hash = Column(String(128), nullable=False, comment="密码哈希")
    role = Column(String(20), default="keeper", comment="角色：admin/keeper/viewer")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")


class InboundMain(Base):
    """入库主表"""
    __tablename__ = "inbound_main"

    id = Column(Integer, primary_key=True, autoincrement=True)
    doc_no = Column(String(50), nullable=False, unique=True, comment="单据号")
    inbound_date = Column(Date, nullable=False, comment="入库日期")
    canteen_id = Column(Integer, ForeignKey("canteen.id"), nullable=False, comment="食堂ID")
    supplier_id = Column(Integer, ForeignKey("supplier.id"), comment="供应商")
    handler = Column(String(30), comment="经手人")
    keeper = Column(String(30), comment="仓管员")
    remark = Column(Text, comment="备注")
    total_amount = Column(Numeric(12, 2), comment="总金额")
    source = Column(String(20), default="manual", comment="来源：manual/excel/imported")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    created_by = Column(String(50), comment="创建人")

    # ORM关系
    canteen = relationship("Canteen", lazy="joined")
    supplier = relationship("Supplier", lazy="joined")
    details = relationship("InboundDetail", back_populates="main", lazy="selectin")

    __table_args__ = (
        Index("ix_inbound_date", "inbound_date"),
        Index("ix_inbound_canteen", "canteen_id"),
    )


class InboundDetail(Base):
    """入库明细表"""
    __tablename__ = "inbound_detail"

    id = Column(Integer, primary_key=True, autoincrement=True)
    main_id = Column(Integer, ForeignKey("inbound_main.id"), nullable=False, comment="主表ID")
    category_id = Column(String(4), ForeignKey("category.id"), comment="类别")
    food_name = Column(String(50), nullable=False, comment="食材名称")
    spec = Column(String(50), comment="规格")
    unit = Column(String(10), nullable=False, comment="单位")
    quantity = Column(Numeric(10, 2), nullable=False, comment="数量")
    unit_price = Column(Numeric(10, 2), nullable=False, comment="单价")
    amount = Column(Numeric(12, 2), nullable=False, comment="金额")
    expiry_date = Column(Date, comment="保质期")
    storage_location = Column(String(50), comment="存放位置")
    seq_no = Column(Integer, comment="序号")

    # ORM关系
    main = relationship("InboundMain", back_populates="details")
    category = relationship("Category", lazy="joined")


class OutboundMain(Base):
    """出库主表"""
    __tablename__ = "outbound_main"

    id = Column(Integer, primary_key=True, autoincrement=True)
    doc_no = Column(String(50), nullable=False, unique=True, comment="单据号")
    outbound_date = Column(Date, nullable=False, comment="出库日期")
    canteen_id = Column(Integer, ForeignKey("canteen.id"), nullable=False, comment="食堂ID")
    total_amount = Column(Numeric(12, 2), default=0, comment="总金额")
    source = Column(String(20), default="manual", comment="来源：manual/excel/quick")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    created_by = Column(String(50), comment="创建人")

    # ORM关系
    canteen = relationship("Canteen", lazy="joined")
    details = relationship("OutboundDetail", back_populates="main", lazy="selectin")

    __table_args__ = (
        Index("ix_outbound_date", "outbound_date"),
        Index("ix_outbound_canteen", "canteen_id"),
    )


class OutboundDetail(Base):
    """出库明细表"""
    __tablename__ = "outbound_detail"

    id = Column(Integer, primary_key=True, autoincrement=True)
    main_id = Column(Integer, ForeignKey("outbound_main.id"), nullable=False, comment="主表ID")
    food_name = Column(String(50), nullable=False, comment="食材名称")
    unit = Column(String(10), nullable=False, comment="单位")
    quantity = Column(Numeric(10, 2), nullable=False, comment="数量")
    unit_price = Column(Numeric(10, 2), nullable=False, comment="单价")
    amount = Column(Numeric(12, 2), nullable=False, comment="金额")
    receiver = Column(String(30), comment="领用人")
    seq_no = Column(Integer, comment="序号")

    # ORM关系
    main = relationship("OutboundMain", back_populates="details")


class StockSnapshot(Base):
    """库存快照表"""
    __tablename__ = "stock_snapshot"

    id = Column(Integer, primary_key=True, autoincrement=True)
    canteen_id = Column(Integer, ForeignKey("canteen.id"), nullable=False, comment="食堂ID")
    food_name = Column(String(50), nullable=False, comment="食材名称")
    category_id = Column(String(4), ForeignKey("category.id"), comment="类别")
    year = Column(Integer, nullable=False, comment="年")
    month = Column(Integer, nullable=False, comment="月")
    initial_stock = Column(Numeric(10, 2), comment="期初库存")
    total_inbound = Column(Numeric(10, 2), comment="入库累计")
    total_outbound = Column(Numeric(10, 2), comment="出库累计")
    current_stock = Column(Numeric(10, 2), comment="现有库存")
    reference_price = Column(Numeric(10, 2), comment="参考单价")
    stock_value = Column(Numeric(12, 2), comment="库存价值")
    snapshot_type = Column(String(10), comment="快照类型")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    __table_args__ = (
        UniqueConstraint("canteen_id", "food_name", "year", "month", name="uq_stock_monthly"),
        Index("ix_stock_canteen", "canteen_id"),
    )


class Budget(Base):
    """预算表"""
    __tablename__ = "budget"

    id = Column(Integer, primary_key=True, autoincrement=True)
    canteen_id = Column(Integer, ForeignKey("canteen.id"), nullable=False, comment="食堂ID")
    year = Column(Integer, nullable=False, comment="年")
    month = Column(Integer, nullable=False, comment="月")
    meal_standard = Column(Numeric(6, 2), comment="餐标（元/人/天）")
    estimated_students = Column(Integer, comment="预估人数")
    working_days = Column(Integer, comment="工作日数")
    total_budget = Column(Numeric(12, 2), comment="月度预算总额")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, onupdate=datetime.now, comment="更新时间")

    __table_args__ = (
        UniqueConstraint("canteen_id", "year", "month", name="uq_budget_monthly"),
    )


class Settings(Base):
    """系统配置表"""
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(50), nullable=False, unique=True, comment="配置项名称")
    value = Column(Text, comment="配置值")
    description = Column(String(200), comment="说明")
    updated_at = Column(DateTime, onupdate=datetime.now, comment="更新时间")


class HolidayData(Base):
    """节假日数据表"""
    __tablename__ = "holiday_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, unique=True, comment="日期")
    holiday_type = Column(String(20), comment="假日类型：holiday/workday/other")
    description = Column(String(100), comment="说明（节假日名称）")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")


class PriceHistory(Base):
    """单价历史表"""
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    canteen_id = Column(Integer, ForeignKey("canteen.id"), nullable=False, comment="食堂ID")
    food_name = Column(String(50), nullable=False, comment="食材名称")
    unit_price = Column(Numeric(10, 2), nullable=False, comment="单价")
    supplier_id = Column(Integer, ForeignKey("supplier.id"), comment="供应商")
    record_date = Column(Date, nullable=False, comment="记录日期")
    doc_no = Column(String(50), comment="关联单据号")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    __table_args__ = (
        Index("ix_price_food", "food_name"),
        Index("ix_price_date", "record_date"),
    )


class ImportedFile(Base):
    """已导入文件记录表"""
    __tablename__ = "imported_files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_hash = Column(String(64), nullable=False, unique=True, comment="文件SHA256哈希")
    original_filename = Column(String(255), nullable=False, comment="原始文件名")
    canteen_id = Column(Integer, ForeignKey("canteen.id"), nullable=False, comment="导入食堂ID")
    import_date = Column(Date, nullable=False, comment="导入日期")
    imported_by = Column(String(50), comment="导入人")
    imported_at = Column(DateTime, default=datetime.now, comment="导入时间")
    record_count = Column(Integer, default=0, comment="导入记录数")

    __table_args__ = (
        Index("ix_imported_file_hash", "file_hash"),
        Index("ix_imported_file_canteen", "canteen_id"),
    )
