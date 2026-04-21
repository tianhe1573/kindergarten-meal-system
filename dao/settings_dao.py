# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 系统设置数据访问层
"""

from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from db.models import Settings


class SettingsDAO:
    """系统设置数据访问"""

    @staticmethod
    def get(db: Session, key: str) -> Optional[str]:
        """获取设置值"""
        setting = db.query(Settings).filter(Settings.key == key).first()
        return setting.value if setting else None

    @staticmethod
    def get_int(db: Session, key: str, default: int = 0) -> int:
        """获取整数设置"""
        value = SettingsDAO.get(db, key)
        if value:
            try:
                return int(value)
            except:
                return default
        return default

    @staticmethod
    def get_float(db: Session, key: str, default: float = 0.0) -> float:
        """获取浮点数设置"""
        value = SettingsDAO.get(db, key)
        if value:
            try:
                return float(value)
            except:
                return default
        return default

    @staticmethod
    def get_bool(db: Session, key: str, default: bool = False) -> bool:
        """获取布尔设置"""
        value = SettingsDAO.get(db, key)
        if value:
            return value.lower() in ('true', '1', 'yes')
        return default

    @staticmethod
    def save(db: Session, key: str, value: str) -> Settings:
        """保存设置"""
        setting = db.query(Settings).filter(Settings.key == key).first()
        if setting:
            setting.value = value
        else:
            setting = Settings(key=key, value=value)
            db.add(setting)
        db.commit()
        db.refresh(setting)
        return setting

    @staticmethod
    def get_all(db: Session) -> Dict[str, str]:
        """获取所有设置"""
        settings = db.query(Settings).all()
        return {s.key: s.value for s in settings}
