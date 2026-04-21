# -*- coding: utf-8 -*-
"""创建imported_files表"""

import hashlib
from db.database import engine, Base
from db.models import ImportedFile

def create_imported_files_table():
    """创建imported_files表"""
    Base.metadata.create_all(engine, tables=[ImportedFile.__table__])
    print("[OK] imported_files table created")

if __name__ == "__main__":
    create_imported_files_table()
