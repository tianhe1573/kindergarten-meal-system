# -*- coding: utf-8 -*-
"""
数据库迁移脚本 - 添加 outbound_main.total_amount 字段

运行此脚本将修改数据库表结构
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import SessionLocal, engine
from sqlalchemy import text


def migrate():
    """执行迁移"""
    print("=" * 50)
    print("数据库迁移: 添加 outbound_main.total_amount")
    print("=" * 50)

    db = SessionLocal()
    try:
        # 检查字段是否已存在
        result = db.execute(text("PRAGMA table_info(outbound_main)"))
        columns = [row[1] for row in result.fetchall()]

        if 'total_amount' in columns:
            print("  字段 total_amount 已存在，跳过迁移")
            return True

        # 添加字段
        print("  添加字段 total_amount...")
        db.execute(text("""
            ALTER TABLE outbound_main 
            ADD COLUMN total_amount NUMERIC(12, 2) DEFAULT 0
        """))
        db.commit()

        print("  迁移成功！")
        return True

    except Exception as e:
        print(f"  迁移失败: {e}")
        db.rollback()
        return False
    finally:
        db.close()


if __name__ == "__main__":
    success = migrate()
    sys.exit(0 if success else 1)
