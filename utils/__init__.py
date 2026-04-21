# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 工具模块初始化
"""

from utils.doc_no_generator import DocNoGenerator
from utils.password import hash_password, verify_password

__all__ = ["DocNoGenerator", "hash_password", "verify_password"]
