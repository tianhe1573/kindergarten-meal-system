# -*- coding: utf-8 -*-
"""
Excel导入工具
支持入库单/出库单Excel文件解析
"""

import re
import pandas as pd
from io import BytesIO
from datetime import datetime, date
from decimal import Decimal
from typing import List, Dict, Tuple, Optional, Set


def clean_food_name(name: str, keep_original: bool = False) -> str:
    """
    清理食材名称：去掉品牌前缀和规格后缀
    例如：精品五花肉(带皮带肥) → 五花肉
          有机大白菜（精选） → 大白菜
          绿色大米 → 大米
    
    参数:
        name: 食材名称
        keep_original: 是否保留原始名称（True时不做任何清理）
    """
    if keep_original:
        return name.strip()
    
    import re
    name = name.strip()
    # 去掉品牌前缀
    brand_prefixes = [
        "精品", "有机", "绿色", "无公害", "特级", "A级", "B级", "C级",
        "散装", "新鲜", "优质", "优选", "精选", "一级", "国产", "进口",
        "当日", "当天", "生态", "农家", "土特产",
    ]
    for prefix in brand_prefixes:
        if name.startswith(prefix):
            name = name[len(prefix):]
    # 去掉括号内内容（规格、产地等）
    name = re.sub(r'[（(].*?[)）]', '', name)
    name = re.sub(r'\s+', ' ', name)
    return name.strip()


# ------------------------------------------------------------
# 旧台账常见分类名 → 标准分类ID 映射（兜底用）
# ------------------------------------------------------------
_CATEGORY_ALIAS_MAP = {
    # S01: 蔬菜
    "蔬菜":       "S01",
    "叶菜":       "S01",
    "根茎":       "S01",
    "瓜果":       "S01",
    "豆制品":     "S01",
    "菌类":       "S01",
    "青椒":       "S01",
    "西红柿":     "S01",
    "土豆":       "S01",
    "白菜":       "S01",
    # S02: 水果
    "水果":       "S02",
    "苹果":       "S02",
    "香蕉":       "S02",
    "橙子":       "S02",
    "葡萄":       "S02",
    # S03: 其他 食材
    "其他":       "S03",
    "杂粮":       "S03",
    "干菜":       "S03",
    "粉丝":       "S03",
    # S04: 肉 蛋 奶
    "肉类":       "S04",
    "猪肉":       "S04",
    "牛肉":       "S04",
    "禽肉":       "S04",
    "鸡肉":       "S04",
    "鸭肉":       "S04",
    "鸡蛋":       "S04",
    "牛奶":       "S04",
    "酸奶":       "S04",
    "鲜肉":       "S04",
    # S05: 米面油
    "米面":       "S05",
    "主食":       "S05",
    "大米":       "S05",
    "面粉":       "S05",
    "面条":       "S05",
    "食用油":     "S05",
    "油":         "S05",
    "粮油":       "S05",
    "花生油":     "S05",
    "色拉油":     "S05",
    "调和油":     "S05",
    # S06: 干料 添加剂
    "调味品":     "S06",
    "酱油":       "S06",
    "醋":         "S06",
    "盐":         "S06",
    "糖":         "S06",
    "味精":       "S06",
    "酱料":       "S06",
    "豆瓣酱":     "S06",
    "干料":       "S06",
    "香料":       "S06",
    "添加剂":     "S06",
    "半成品":     "S06",
    "干货":       "S06",
}


class InboundExcelImporter:
    """入库单Excel导入器"""

    @staticmethod
    def parse_old_ledger(
        file_bytes: bytes,
        default_supplier: str = None,
        existing_categories: Dict[str, str] = None,
    ) -> Tuple[List[Dict], List[str], Set[str]]:
        """
        解析旧台账格式Excel（每sheet一天）

        参数:
            file_bytes: 文件字节内容
            default_supplier: 默认供应商名（解析失败时兜底）
            existing_categories: {分类名: 分类ID} 映射，用于判断哪些分类是新增的

        返回: (成功列表, 错误列表, 新分类名集合)
            - 新分类名集合：在Excel中发现但不在 existing_categories 中的分类名
        """
        success_list = []
        error_list = []
        new_categories: Set[str] = set()
        existing_categories = existing_categories or {}

        try:
            all_sheets = pd.read_excel(BytesIO(file_bytes), sheet_name=None, header=None)
        except Exception as e:
            error_list.append(f"文件读取失败：{str(e)}")
            return [], error_list, set()

        for sheet_name, df in all_sheets.items():
            sheet_data, sheet_errors, sheet_new_cats = InboundExcelImporter._parse_sheet(
                df, sheet_name, default_supplier, existing_categories
            )
            success_list.extend(sheet_data)
            error_list.extend(sheet_errors)
            new_categories.update(sheet_new_cats)

        return success_list, error_list, new_categories

    @staticmethod
    def _parse_sheet(
        df: pd.DataFrame,
        sheet_name: str,
        default_supplier: str,
        existing_categories: Dict[str, str],
    ) -> Tuple[List[Dict], List[str], Set[str]]:
        """解析单个sheet，返回(数据, 错误, 新分类名)"""
        data_list = []
        errors = []
        new_categories: Set[str] = set()

        if len(df) < 4:
            errors.append(f"Sheet [{sheet_name}] 行数不足")
            return [], errors, set()

        # 提取日期
        inbound_date = InboundExcelImporter._extract_date(df, sheet_name)
        if not inbound_date:
            errors.append(f"Sheet [{sheet_name}] 无法识别日期")
            return [], errors, set()

        # 提取供应商
        supplier = InboundExcelImporter._extract_supplier(df, default_supplier)

        # 收集该sheet内所有分类名（用于判断是否新增）
        sheet_local_cats: Set[str] = set()

        # 解析数据行（从第4行开始，索引为3）
        current_category = ""  # 延续上一行的分类

        for idx in range(3, len(df)):
            row = df.iloc[idx]

            # 跳过空行
            if pd.isna(row.iloc[2]) or str(row.iloc[2]).strip() == '':
                continue

            # 跳过非数据行
            try:
                qty_val = row.iloc[4]
                if pd.isna(qty_val) or not isinstance(qty_val, (int, float)):
                    continue
            except Exception:
                continue

            food_name_raw = str(row.iloc[2]).strip() if pd.notna(row.iloc[2]) else ""
            if food_name_raw in ('合计', '小计', '总计', '金额合计'):
                continue

            try:
                # 分类列（索引0）可能有分类名
                raw_category = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""

                # 保留原始食材名称用于添加到食材库
                food_name_original = food_name_raw
                # 同时保留一个可能清理过的版本用于其他用途
                food_name = clean_food_name(food_name_raw)
                unit = str(row.iloc[3]).strip() if pd.notna(row.iloc[3]) else "斤"
                quantity = float(row.iloc[4]) if pd.notna(row.iloc[4]) else 0
                unit_price = float(row.iloc[5]) if pd.notna(row.iloc[5]) else 0
                amount = float(row.iloc[6]) if pd.notna(row.iloc[6]) else 0

                if not food_name or quantity <= 0:
                    continue

                # 分类延续：如果当前行分类列有内容，更新当前分类
                # 行为：分类列有内容时 → 该行是新分类的起始
                #        分类列为空时 → 继承上一行的分类
                if raw_category and raw_category not in ('品名', '品  名', '食材', '食材名称', '名称'):
                    current_category = raw_category
                    sheet_local_cats.add(raw_category)

                category = current_category

                data_list.append({
                    "inbound_date":      inbound_date,
                    "supplier":          supplier,
                    "category":          category,
                    "food_name":         food_name,
                    "food_name_original": food_name_original,  # 原始食材名称用于添加到食材库
                    "unit":              unit,
                    "quantity":          Decimal(str(quantity)),
                    "unit_price":        Decimal(str(unit_price)),
                    "amount":            Decimal(str(amount)),
                    "source_sheet":      sheet_name,
                })
            except Exception as e:
                errors.append(f"Sheet [{sheet_name}] 第{idx + 1}行解析失败：{str(e)}")

        # 判断哪些是新分类（在DB中不存在）
        for cat_name in sheet_local_cats:
            # 排除已存在的分类（按名称查）
            if cat_name not in existing_categories and cat_name not in _CATEGORY_ALIAS_MAP:
                new_categories.add(cat_name)

        return data_list, errors, new_categories

    @staticmethod
    def _extract_date(df: pd.DataFrame, sheet_name: str) -> Optional[date]:
        """提取入库日期"""
        # 优先从sheet名提取（如 "1.4" -> 1月4日）
        try:
            if '.' in str(sheet_name):
                parts = str(sheet_name).split('.')
                if len(parts) >= 2:
                    month = int(parts[0])
                    day = int(parts[1])
                    year = datetime.now().year
                    return date(year, month, day)
        except Exception:
            pass

        # 从第2行第4列提取（格式："日期：2026.1.4"）
        try:
            date_str = str(df.iloc[1, 4])
            match = re.search(r'(\d{4})\.(\d{1,2})\.(\d{1,2})', date_str)
            if match:
                return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except Exception:
            pass

        # 从第2行第0列提取（格式："2026年1月4日"）
        try:
            date_str = str(df.iloc[1, 0])
            match = re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日', date_str)
            if match:
                return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except Exception:
            pass

        return None

    @staticmethod
    def _extract_supplier(df: pd.DataFrame, default: str) -> str:
        """从第1行提取供应商名（括号内内容）"""
        try:
            header = str(df.iloc[0, 0])
            match = re.search(r'[（(](.+?)[）)]', header)
            if match:
                return match.group(1).strip()
        except Exception:
            pass
        return default or "未知供应商"

    @staticmethod
    def guess_category_id(category_name: str) -> str:
        """
        根据分类名推测分类ID。
        优先级：精确匹配别名表 > 模糊包含匹配 > 默认S03（其他食材）
        """
        name = category_name.strip()

        # 精确匹配
        if name in _CATEGORY_ALIAS_MAP:
            return _CATEGORY_ALIAS_MAP[name]

        # 模糊匹配
        for key, cat_id in _CATEGORY_ALIAS_MAP.items():
            if key in name or name in key:
                return cat_id

        return "S03"  # 默认"其他食材"


class OutboundExcelImporter:
    """出库单Excel导入器"""

    @staticmethod
    def parse(
        file_bytes: bytes,
        receiver: str = None
    ) -> Tuple[List[Dict], List[str]]:
        """
        解析出库单Excel

        格式要求：
        - 第1行：表头
        - 第2行起：数据
        - 必需列：食材名称、单位、数量
        - 可选列：单价、领用人

        返回: (成功列表, 错误列表)
        """
        success_list = []
        error_list = []

        try:
            df = pd.read_excel(BytesIO(file_bytes), header=0)
        except Exception as e:
            error_list.append(f"文件读取失败：{str(e)}")
            return [], error_list

        col_mapping = {
            "食材名称": ["食材名称", "品名", "食材"],
            "单位":     ["单位"],
            "数量":     ["数量"],
            "单价":     ["单价", "价格"],
            "领用人":   ["领用人", "领料人"],
        }

        actual_cols = {}
        for key, aliases in col_mapping.items():
            for alias in aliases:
                if alias in df.columns:
                    actual_cols[key] = alias
                    break

        if "食材名称" not in actual_cols or "数量" not in actual_cols:
            error_list.append("缺少必需列：食材名称、数量")
            return [], error_list

        for idx, row in df.iterrows():
            try:
                food_name = str(row[actual_cols["食材名称"]]).strip()
                if not food_name or food_name == 'nan':
                    continue
                if food_name in ('合计', '小计', '总计', '金额合计'):
                    continue

                unit = str(row.get(actual_cols.get("单位", ""), "斤")).strip()
                quantity = float(row[actual_cols["数量"]])

                if quantity <= 0:
                    continue

                unit_price = 0.0
                if "单价" in actual_cols:
                    unit_price = float(row[actual_cols["单价"]]) if pd.notna(row[actual_cols["单价"]]) else 0.0

                row_receiver = receiver
                if "领用人" in actual_cols and pd.notna(row[actual_cols["领用人"]]):
                    row_receiver = str(row[actual_cols["领用人"]]).strip()

                success_list.append({
                    "food_name":   food_name,
                    "unit":        unit if unit != 'nan' else "斤",
                    "quantity":    Decimal(str(quantity)),
                    "unit_price":  Decimal(str(unit_price)),
                    "receiver":    row_receiver,
                })
            except Exception as e:
                error_list.append(f"第{idx + 2}行解析失败：{str(e)}")

        return success_list, error_list
