# -*- coding: utf-8 -*-
"""清理食材分类数据并重新从旧台账导入"""
import sys
sys.path.insert(0, r'D:\KMS')

from db.database import SessionLocal, engine
from db.models import Category, Food, InboundDetail, StockSnapshot
import hashlib
from datetime import date
from decimal import Decimal
import pandas as pd
from pathlib import Path

def clear_category_data():
    """清空分类相关数据"""
    db = SessionLocal()
    try:
        # 1. 清空StockSnapshot的category_id
        db.query(StockSnapshot).update({StockSnapshot.category_id: ""})
        
        # 2. 清空Food表的category_id
        db.query(Food).update({Food.category_id: None})
        
        # 3. 删除Categories表所有记录
        db.query(Category).delete()
        
        db.commit()
        print("✅ 已清空分类数据")
        return True
    except Exception as e:
        db.rollback()
        print(f"❌ 清空失败：{e}")
        return False
    finally:
        db.close()

def get_categories_from_old_ledger():
    """从旧台账Excel中提取所有食材分类"""
    old_file = r"E:\食堂\原始入库单\1月幼儿入库.xlsx"
    
    categories = set()
    
    try:
        import openpyxl
        wb = openpyxl.load_workbook(old_file, data_only=True)
        
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            
            # 从第4行开始检查分类列（第1列，索引0）
            for row_idx in range(4, ws.max_row + 1):
                cell_val = ws.cell(row=row_idx, column=1).value
                if cell_val and str(cell_val).strip():
                    categories.add(str(cell_val).strip())
        
        wb.close()
        print(f"✅ 从旧台账发现 {len(categories)} 个分类：{categories}")
        return categories
    except Exception as e:
        print(f"❌ 读取旧台账失败：{e}")
        return set()

def import_categories(categories):
    """将分类批量导入数据库"""
    db = SessionLocal()
    try:
        for cat_name in sorted(categories):
            if cat_name.strip():
                cat = Category(name=cat_name.strip())
                db.add(cat)
        
        db.commit()
        print(f"✅ 已导入 {len(categories)} 个分类到数据库")
        return True
    except Exception as e:
        db.rollback()
        print(f"❌ 导入分类失败：{e}")
        return False
    finally:
        db.close()

def main():
    print("=" * 50)
    print("开始清理并重新导入食材分类")
    print("=" * 50)
    
    # Step 1: 清空现有分类数据
    print("\n[1/3] 清空现有分类数据...")
    if not clear_category_data():
        return
    
    # Step 2: 从旧台账提取分类
    print("\n[2/3] 从旧台账提取分类...")
    categories = get_categories_from_old_ledger()
    if not categories:
        print("未发现分类，退出")
        return
    
    # Step 3: 导入分类到数据库
    print("\n[3/3] 导入分类到数据库...")
    import_categories(categories)
    
    print("\n" + "=" * 50)
    print("完成！请刷新页面查看效果。")
    print("=" * 50)

if __name__ == "__main__":
    main()
