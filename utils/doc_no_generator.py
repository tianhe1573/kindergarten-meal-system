# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 单据号生成工具
"""

from datetime import date
from sqlalchemy.orm import Session


class DocNoGenerator:
    """单据号生成器"""

    @staticmethod
    def generate_inbound_no(db: Session, inbound_date: date, canteen_id: int) -> str:
        """
        生成入库单据号
        格式: RK-YYYYMMDD-NNN
        
        Args:
            db: 数据库会话
            inbound_date: 入库日期
            canteen_id: 食堂ID
            
        Returns:
            单据号，如 "RK-20260419-001"
        """
        from dao.inbound_dao import InboundDAO
        
        prefix = "RK"
        date_str = inbound_date.strftime("%Y%m%d")
        max_seq = InboundDAO.get_max_seq(db, inbound_date, canteen_id)
        next_seq = max_seq + 1
        
        return f"{prefix}-{date_str}-{next_seq:03d}"

    @staticmethod
    def generate_outbound_no(db: Session, outbound_date: date, canteen_id: int) -> str:
        """
        生成出库单据号
        格式: CK-YYYYMMDD-NNN
        
        Args:
            db: 数据库会话
            outbound_date: 出库日期
            canteen_id: 食堂ID
            
        Returns:
            单据号，如 "CK-20260419-001"
        """
        from dao.outbound_dao import OutboundDAO
        
        prefix = "CK"
        date_str = outbound_date.strftime("%Y%m%d")
        max_seq = OutboundDAO.get_max_seq(db, outbound_date, canteen_id)
        next_seq = max_seq + 1
        
        return f"{prefix}-{date_str}-{next_seq:03d}"

    @staticmethod
    def generate_no(prefix: str, seq: int, doc_date: date = None) -> str:
        """
        通用单据号生成
        
        Args:
            prefix: 前缀，"RK" 或 "CK"
            seq: 序号
            doc_date: 日期，默认今天
            
        Returns:
            单据号，如 "RK-20260419-001"
        """
        if doc_date is None:
            doc_date = date.today()
        date_str = doc_date.strftime("%Y%m%d")
        return f"{prefix}-{date_str}-{seq:03d}"
