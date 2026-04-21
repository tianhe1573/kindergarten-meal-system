# -*- coding: utf-8 -*-
"""DAO层 - 已导入文件记录"""

from datetime import date
from typing import Optional, List
from sqlalchemy.orm import Session
from db.models import ImportedFile


class ImportedFileDAO:
    """已导入文件记录DAO"""

    @staticmethod
    def check_exists(db: Session, file_hash: str, canteen_id: int) -> Optional[ImportedFile]:
        """检查文件是否已导入过"""
        return db.query(ImportedFile).filter(
            ImportedFile.file_hash == file_hash,
            ImportedFile.canteen_id == canteen_id
        ).first()

    @staticmethod
    def create(db: Session, file_hash: str, original_filename: str, canteen_id: int,
               import_date: date, imported_by: str = None, record_count: int = 0) -> ImportedFile:
        """记录文件导入"""
        record = ImportedFile(
            file_hash=file_hash,
            original_filename=original_filename,
            canteen_id=canteen_id,
            import_date=import_date,
            imported_by=imported_by,
            record_count=record_count
        )
        db.add(record)
        return record

    @staticmethod
    def get_by_canteen(db: Session, canteen_id: int, limit: int = 50) -> List[ImportedFile]:
        """获取食堂的导入历史"""
        return db.query(ImportedFile).filter(
            ImportedFile.canteen_id == canteen_id
        ).order_by(ImportedFile.imported_at.desc()).limit(limit).all()

    @staticmethod
    def get_by_hash(db: Session, file_hash: str) -> Optional[ImportedFile]:
        """根据哈希查找导入记录"""
        return db.query(ImportedFile).filter(
            ImportedFile.file_hash == file_hash
        ).first()

    @staticmethod
    def delete_by_hash(db: Session, file_hash: str) -> bool:
        """根据哈希删除导入记录"""
        record = db.query(ImportedFile).filter(
            ImportedFile.file_hash == file_hash
        ).first()
        if record:
            db.delete(record)
            db.commit()
            return True
        return False
