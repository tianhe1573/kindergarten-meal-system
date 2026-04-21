# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 数据库连接与初始化
"""

import os
import bcrypt
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

from config import DATABASE_URL, DATABASE_PATH, CANTEEN_INIT_DATA, DEFAULT_ADMIN
from db.models import Base, Category, Canteen, User, Settings, HolidayData

# 创建引擎
engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)

# 会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """获取数据库会话（用于依赖注入）"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str) -> str:
    """哈希密码"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def init_database():
    """初始化数据库：创建表 + 初始数据"""
    # 确保数据目录存在
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    # 创建所有表
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 初始化食堂数据
        if db.query(Canteen).count() == 0:
            for name in CANTEEN_INIT_DATA:
                canteen = Canteen(name=name[0])
                db.add(canteen)
            db.commit()

        # 初始化默认管理员账号
        if db.query(User).count() == 0:
            admin = User(
                account=DEFAULT_ADMIN["account"],
                password_hash=hash_password(DEFAULT_ADMIN["password"]),
                role=DEFAULT_ADMIN["role"]
            )
            db.add(admin)
            db.commit()

        # 初始化系统设置
        if db.query(Settings).count() == 0:
            from config import DEFAULT_SETTINGS
            for key, value in DEFAULT_SETTINGS.items():
                if isinstance(value, (list, dict)):
                    value = str(value)
                setting = Settings(key=key, value=str(value))
                db.add(setting)
            db.commit()

    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_database()
