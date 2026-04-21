# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 数据清理服务
用于清空测试数据
"""

from typing import Dict
from sqlalchemy.orm import Session
from sqlalchemy import text


class DataClearService:
    """数据清理服务"""

    # 需要清空的表（按外键依赖顺序）
    TABLES_TO_CLEAR = [
        # 业务数据表
        "outbound_detail",           # 出库明细
        "outbound_main",             # 出库主表
        "inbound_detail",            # 入库明细
        "inbound_main",              # 入库主表
        "stock_snapshot",            # 库存快照
        "imported_files",            # 导入文件记录
        "price_history",             # 单价历史
        "budget",                    # 预算
        "supplier_change_log",       # 供应商变更记录
        # 字典表（可选清空）
        "supplier",                  # 供应商
        "staff",                     # 人员
        "food",                      # 食材名称
        "category",                  # 类别
    ]

    # 只清空业务数据（保留字典和系统设置）
    BUSINESS_TABLES_ONLY = [
        "outbound_detail",
        "outbound_main",
        "inbound_detail",
        "inbound_main",
        "stock_snapshot",
        "imported_files",
        "price_history",
        "budget",
    ]

    @staticmethod
    def clear_all(db: Session) -> Dict:
        """
        清空所有业务数据和字典数据（保留食堂和用户账号）

        Returns:
            {"success": True, "tables_cleared": [...], "rows_deleted": {...}}
        """
        try:
            rows_deleted = {}
            tables_cleared = []

            for table in DataClearService.TABLES_TO_CLEAR:
                # 检查表是否存在
                result = db.execute(text(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'"))
                if not result.fetchone():
                    continue

                # 获取删除前的数量
                count_result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = count_result.scalar()

                if count > 0:
                    # 删除数据
                    db.execute(text(f"DELETE FROM {table}"))
                    rows_deleted[table] = count
                    tables_cleared.append(table)

            db.commit()

            return {
                "success": True,
                "message": f"成功清空 {len(tables_cleared)} 个表",
                "tables_cleared": tables_cleared,
                "rows_deleted": rows_deleted
            }

        except Exception as e:
            db.rollback()
            return {
                "success": False,
                "message": f"清空失败: {str(e)}"
            }

    @staticmethod
    def clear_business_only(db: Session) -> Dict:
        """
        只清空业务数据（保留字典表如供应商、食材分类等）

        Returns:
            {"success": True, "tables_cleared": [...], "rows_deleted": {...}}
        """
        try:
            rows_deleted = {}
            tables_cleared = []

            for table in DataClearService.BUSINESS_TABLES_ONLY:
                # 检查表是否存在
                result = db.execute(text(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'"))
                if not result.fetchone():
                    continue

                # 获取删除前的数量
                count_result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = count_result.scalar()

                if count > 0:
                    # 删除数据
                    db.execute(text(f"DELETE FROM {table}"))
                    rows_deleted[table] = count
                    tables_cleared.append(table)

            db.commit()

            return {
                "success": True,
                "message": f"成功清空 {len(tables_cleared)} 个业务表",
                "tables_cleared": tables_cleared,
                "rows_deleted": rows_deleted
            }

        except Exception as e:
            db.rollback()
            return {
                "success": False,
                "message": f"清空失败: {str(e)}"
            }

    @staticmethod
    def get_data_stats(db: Session) -> Dict:
        """
        获取各表数据统计

        Returns:
            {"table_name": row_count, ...}
        """
        stats = {}
        all_tables = DataClearService.TABLES_TO_CLEAR + ["canteen", "user", "settings"]

        for table in all_tables:
            result = db.execute(text(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'"))
            if result.fetchone():
                count_result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                stats[table] = count_result.scalar()

        return stats
