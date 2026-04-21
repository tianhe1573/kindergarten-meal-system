# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 出入库历史查询页面
对应需求文档 第11项功能（P1）+ 需求19（按天查询）
"""

import streamlit as st
import pandas as pd
from datetime import date, datetime
from decimal import Decimal
from db.database import SessionLocal
from dao.inbound_dao import InboundDAO
from dao.outbound_dao import OutboundDAO
from dao.category_dao import CategoryDAO
from dao.supplier_dao import SupplierDAO
from dao.staff_dao import StaffDAO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
import tempfile
import os


def render():
    """渲染出入库历史查询页面"""
    st.header("🔍 出入库历史查询")

    canteen_id = st.session_state.get("canteen_id", 1)
    today = date.today()

    db = SessionLocal()
    try:
        # Tab切换
        tab1, tab2 = st.tabs(["入库历史", "出库历史"])

        # === 入库历史 ===
        with tab1:
            st.subheader("入库历史查询")
            
            # 查询模式选择（需求19：按天查询）
            query_mode = st.radio("查询模式", ["按月查询", "按天查询"], horizontal=True, key="in_query_mode")
            
            # 查询条件
            if query_mode == "按月查询":
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    query_year = st.selectbox("年份", range(today.year - 1, today.year + 2), index=1, key="in_query_year")
                with col2:
                    query_month = st.selectbox("月份", list(range(1, 13)) + ["全部"], index=today.month - 1, key="in_query_month")
                with col3:
                    categories = CategoryDAO.get_all(db)
                    category_options = ["全部"] + [c.name for c in categories]
                    query_category = st.selectbox("类别", category_options, key="in_query_category")
                with col4:
                    suppliers = SupplierDAO.get_all(db)
                    supplier_options = ["全部"] + [s.name for s in suppliers]
                    query_supplier = st.selectbox("供应商", supplier_options, key="in_query_supplier")
            else:
                # 按天查询模式
                col1, col2, col3 = st.columns(3)
                with col1:
                    query_date = st.date_input("选择日期", value=today, key="in_query_date", format="YYYY/MM/DD")
                with col2:
                    categories = CategoryDAO.get_all(db)
                    category_options = ["全部"] + [c.name for c in categories]
                    query_category = st.selectbox("类别", category_options, key="in_query_category_day")
                with col3:
                    suppliers = SupplierDAO.get_all(db)
                    supplier_options = ["全部"] + [s.name for s in suppliers]
                    query_supplier = st.selectbox("供应商", supplier_options, key="in_query_supplier_day")
            
            # 关键词搜索
            keyword = st.text_input("食材名称搜索", placeholder="输入关键词筛选...", key="in_keyword")
            
            if st.button("查询入库记录", type="primary", key="query_inbound"):
                with st.spinner("查询中..."):
                    if query_mode == "按月查询":
                        # 按月查询
                        month_val = None if query_month == "全部" else query_month
                        inbound_mains = InboundDAO.get_by_month(db, query_year, month_val, canteen_id)
                        query_year_display = query_year
                        query_month_display = query_month
                    else:
                        # 按天查询（需求19）
                        inbound_mains = InboundDAO.get_by_date(db, query_date, canteen_id)
                        query_year_display = query_date.year
                        query_month_display = query_date.month
                    
                    # 转换为明细列表
                    detail_list = []
                    for main in inbound_mains:
                        # 供应商筛选
                        if query_supplier != "全部":
                            if not main.supplier or main.supplier.name != query_supplier:
                                continue
                        
                        for detail in main.details:
                            # 类别筛选
                            if query_category != "全部":
                                cat = next((c for c in categories if c.id == detail.category_id), None)
                                if not cat or cat.name != query_category:
                                    continue
                            
                            # 关键词筛选
                            if keyword and keyword.lower() not in detail.food_name.lower():
                                continue
                            
                            detail_list.append({
                                "日期": main.inbound_date,
                                "单据号": main.doc_no,
                                "供应商": main.supplier.name if main.supplier else "-",
                                "类别": detail.category_id,
                                "食材名称": detail.food_name,
                                "单位": detail.unit,
                                "数量": float(detail.quantity),
                                "单价": float(detail.unit_price),
                                "金额": float(detail.amount),
                            })
                    
                    st.session_state.inbound_query_result = detail_list
                    st.session_state.inbound_query_mode = query_mode
                    st.session_state.inbound_query_year = query_year_display
                    st.session_state.inbound_query_month = query_month_display
            
            # 显示结果
            if st.session_state.get("inbound_query_result"):
                result = st.session_state.inbound_query_result
                query_mode_used = st.session_state.get("inbound_query_mode", "按月查询")
                
                # 统计汇总
                st.write(f"**共 {len(result)} 条记录**")
                
                # 总金额
                total_amount = sum(r["金额"] for r in result)
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("总入库金额", f"¥{total_amount:,.2f}")
                with col2:
                    st.metric("入库笔数", f"{len(set(r['单据号'] for r in result))} 笔")
                with col3:
                    st.metric("食材种类", f"{len(set(r['食材名称'] for r in result))} 种")
                
                # 按类别汇总
                df_result = pd.DataFrame(result)
                if not df_result.empty:
                    st.write("**按类别汇总**")
                    category_summary = df_result.groupby("类别").agg({
                        "金额": "sum",
                        "数量": "sum"
                    }).reset_index()
                    category_summary.columns = ["类别", "金额", "数量"]
                    st.dataframe(category_summary, width='stretch', hide_index=True)
                
                # 明细列表
                st.write("**明细列表**")
                st.dataframe(
                    df_result,
                    width='stretch',
                    hide_index=True,
                    column_config={
                        "日期": st.column_config.DateColumn("日期"),
                        "金额": st.column_config.NumberColumn("金额", format="%.2f"),
                        "单价": st.column_config.NumberColumn("单价", format="%.2f"),
                        "数量": st.column_config.NumberColumn("数量", format="%.3f"),
                    }
                )
                
                # 导出按钮
                if st.button("📥 导出Excel", key="export_inbound"):
                    q_year = st.session_state.get("inbound_query_year", today.year)
                    q_month = st.session_state.get("inbound_query_month", today.month)
                    q_mode = st.session_state.get("inbound_query_mode", "按月查询")
                    period_str = f"{q_year}年{q_month if q_month != '全部' else '全年'}"
                    export_file = export_to_excel(result, "入库历史", q_year, q_month, q_mode)
                    if export_file:
                        with open(export_file, "rb") as f:
                            st.download_button(
                                label="下载入库历史.xlsx",
                                data=f,
                                file_name=f"入库历史_{period_str}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )

        # === 出库历史 ===
        with tab2:
            st.subheader("出库历史查询")
            
            # 查询模式选择（需求19：按天查询）
            query_mode_out = st.radio("查询模式", ["按月查询", "按天查询"], horizontal=True, key="out_query_mode")
            
            # 查询条件
            if query_mode_out == "按月查询":
                col1, col2, col3 = st.columns(3)
                with col1:
                    query_year_out = st.selectbox("年份", range(today.year - 1, today.year + 2), index=1, key="out_query_year")
                with col2:
                    query_month_out = st.selectbox("月份", list(range(1, 13)) + ["全部"], index=today.month - 1, key="out_query_month")
                with col3:
                    receivers = StaffDAO.get_receivers(db)
                    receiver_options = ["全部"] + [r.name for r in receivers]
                    query_receiver = st.selectbox("领用人", receiver_options, key="out_query_receiver")
            else:
                # 按天查询模式
                col1, col2, col3 = st.columns(3)
                with col1:
                    query_date_out = st.date_input("选择日期", value=today, key="out_query_date", format="YYYY/MM/DD")
                with col2:
                    receivers = StaffDAO.get_receivers(db)
                    receiver_options = ["全部"] + [r.name for r in receivers]
                    query_receiver = st.selectbox("领用人", receiver_options, key="out_query_receiver_day")
                with col3:
                    pass  # 占位保持对齐
            
            keyword_out = st.text_input("食材名称搜索", placeholder="输入关键词筛选...", key="out_keyword")
            
            if st.button("查询出库记录", type="primary", key="query_outbound"):
                with st.spinner("查询中..."):
                    if query_mode_out == "按月查询":
                        month_val = None if query_month_out == "全部" else query_month_out
                        outbound_mains = OutboundDAO.get_by_month(db, query_year_out, month_val, canteen_id)
                        query_year_display = query_year_out
                        query_month_display = query_month_out
                    else:
                        # 按天查询（需求19）
                        outbound_mains = OutboundDAO.get_by_date(db, query_date_out, canteen_id)
                        query_year_display = query_date_out.year
                        query_month_display = query_date_out.month
                    
                    detail_list = []
                    for main in outbound_mains:
                        for detail in main.details:
                            # 领用人筛选
                            if query_receiver != "全部":
                                if detail.receiver != query_receiver:
                                    continue
                            
                            # 关键词筛选
                            if keyword_out and keyword_out.lower() not in detail.food_name.lower():
                                continue
                            
                            detail_list.append({
                                "日期": main.outbound_date,
                                "单据号": main.doc_no,
                                "食材名称": detail.food_name,
                                "单位": detail.unit,
                                "数量": float(detail.quantity),
                                "单价": float(detail.unit_price),
                                "金额": float(detail.amount),
                                "领用人": detail.receiver or "-",
                                "来源": "一键出库" if main.source == "one_click" else "手动录入"
                            })
                    
                    st.session_state.outbound_query_result = detail_list
                    st.session_state.outbound_query_mode = query_mode_out
                    st.session_state.outbound_query_year = query_year_display
                    st.session_state.outbound_query_month = query_month_display
            
            # 显示结果
            if st.session_state.get("outbound_query_result"):
                result = st.session_state.outbound_query_result
                
                st.write(f"**共 {len(result)} 条记录**")
                
                total_amount = sum(r["金额"] for r in result)
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("总出库金额", f"¥{total_amount:,.2f}")
                with col2:
                    st.metric("出库笔数", f"{len(set(r['单据号'] for r in result))} 笔")
                
                # 按领用人汇总
                df_result = pd.DataFrame(result)
                if not df_result.empty:
                    st.write("**按领用人汇总**")
                    receiver_summary = df_result.groupby("领用人").agg({
                        "金额": "sum",
                        "数量": "sum"
                    }).reset_index()
                    receiver_summary.columns = ["领用人", "金额", "数量"]
                    st.dataframe(receiver_summary, width='stretch', hide_index=True)
                
                # 明细列表
                st.write("**明细列表**")
                st.dataframe(
                    df_result,
                    width='stretch',
                    hide_index=True,
                    column_config={
                        "日期": st.column_config.DateColumn("日期"),
                        "金额": st.column_config.NumberColumn("金额", format="%.2f"),
                        "单价": st.column_config.NumberColumn("单价", format="%.2f"),
                        "数量": st.column_config.NumberColumn("数量", format="%.3f"),
                    }
                )
                
                # 导出按钮
                if st.button("📥 导出Excel", key="export_outbound"):
                    q_year = st.session_state.get("outbound_query_year", today.year)
                    q_month = st.session_state.get("outbound_query_month", today.month)
                    q_mode = st.session_state.get("outbound_query_mode", "按月查询")
                    period_str = f"{q_year}年{q_month if q_month != '全部' else '全年'}"
                    export_file = export_to_excel(result, "出库历史", q_year, q_month, q_mode)
                    if export_file:
                        with open(export_file, "rb") as f:
                            st.download_button(
                                label="下载出库历史.xlsx",
                                data=f,
                                file_name=f"出库历史_{period_str}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )

    finally:
        db.close()


def export_to_excel(data: list, title: str, year: int, month, query_mode: str = "按月") -> str:
    """导出数据到Excel文件
    
    Args:
        data: 数据列表
        title: 标题（入库历史/出库历史）
        year: 年份
        month: 月份（"全部"或具体月份）
        query_mode: 查询模式（"按月"/"按天"）
    """
    if not data:
        return None
    
    wb = Workbook()
    ws = wb.active
    ws.title = title
    
    # 判断是否为单日期导出
    is_single_date = (query_mode == "按天查询")
    
    # 获取单日期和单号（从第一条记录）
    first_date = None
    first_doc_no = ""
    if is_single_date and data:
        first_date = data[0].get("日期")
        first_doc_no = data[0].get("单据号", "")
        if isinstance(first_date, date):
            first_date = first_date.strftime("%Y-%m-%d")
    
    # 确定列：序号 + （排除日期、单据号、来源、领用人后的其他列）
    # 按天导出时，日期和单据号不作为列
    original_headers = list(data[0].keys())
    exclude_cols = ["来源", "领用人"]
    if is_single_date:
        exclude_cols.extend(["日期", "单据号"])
        headers = ["序号"] + [h for h in original_headers if h not in exclude_cols]
    else:
        headers = ["序号", "日期", "单据号"] + [h for h in original_headers if h not in ["日期", "单据号", "来源", "领用人"]]
    
    # 筛选数据：添加序号
    filtered_data = []
    all_receivers = set()
    for idx, row in enumerate(data, 1):
        new_row = {"序号": idx}
        if not is_single_date:
            new_row["日期"] = row.get("日期", "")
            new_row["单据号"] = row.get("单据号", "")
        for key, value in row.items():
            if key not in exclude_cols and key not in ["日期", "单据号"]:
                new_row[key] = value
        # 收集领用人（用于表尾）
        if row.get("领用人") and row.get("领用人") != "-":
            all_receivers.add(row["领用人"])
        filtered_data.append(new_row)
    
    # 计算合计金额
    total_amount = sum(float(r.get("金额", 0)) for r in filtered_data)
    
    # 领用人汇总
    receiver_text = " / ".join(sorted(all_receivers)) if all_receivers else ""
    
    # 标题行（第1行）
    if is_single_date:
        # 单日期：显示 [出/入]库单 [日期] [单号]
        title_short = title.replace("历史", "")
        ws.merge_cells(f'A1:{chr(65+len(headers)-1)}1')
        ws['A1'] = f"{title_short} {first_date} {first_doc_no}"
    else:
        # 按月：显示 [出/入]库历史 - 年月
        period_str = f"{year}年{month if month != '全部' else '全年'}"
        ws.merge_cells(f'A1:{chr(65+len(headers)-1)}1')
        ws['A1'] = f"{title} - {period_str}"
    ws['A1'].font = Font(bold=True, size=14)
    ws['A1'].alignment = Alignment(horizontal='center')
    
    # 表头（第3行）
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="CCE5FF", end_color="CCE5FF", fill_type="solid")
        cell.alignment = Alignment(horizontal='center')
    
    # 数据行（第4行开始）
    for row_idx, row_data in enumerate(filtered_data, 4):
        for col_idx, key in enumerate(headers, 1):
            value = row_data.get(key, "")
            if key == "日期" and isinstance(value, date):
                value = value.strftime("%Y-%m-%d")
            ws.cell(row=row_idx, column=col_idx, value=value)
    
    # 合计行
    total_row = len(filtered_data) + 4
    ws.cell(row=total_row, column=1, value="合计")
    ws.cell(row=total_row, column=1).font = Font(bold=True)
    ws.cell(row=total_row, column=1).alignment = Alignment(horizontal='right')
    
    # 金额列
    amount_col = headers.index("金额") + 1
    ws.cell(row=total_row, column=amount_col, value=total_amount)
    ws.cell(row=total_row, column=amount_col).font = Font(bold=True)
    ws.cell(row=total_row, column=amount_col).number_format = '¥#,##0.00'
    
    # 领用人行
    if receiver_text:
        receiver_row = total_row + 1
        ws.cell(row=receiver_row, column=1, value=f"领用人：{receiver_text}")
        ws.cell(row=receiver_row, column=1).font = Font(bold=True)
    
    # 调整列宽（根据内容自动调整）
    from openpyxl.cell.cell import MergedCell
    for col_idx, header in enumerate(headers, 1):
        col_letter = chr(64 + col_idx)
        max_length = len(header)
        
        # 遍历数据找最大长度
        for row_data in filtered_data:
            value = row_data.get(header, "")
            if value is not None:
                # 处理日期和金额
                if isinstance(value, date):
                    value = value.strftime("%Y-%m-%d")
                value_str = str(value)
                if len(value_str) > max_length:
                    max_length = len(value_str)
        
        # 合计行和领用人行也检查
        if col_idx == 1:
            max_length = max(max_length, len("合计"), len(f"领用人：{receiver_text}") if receiver_text else 0)
        elif col_idx == amount_col:
            max_length = max(max_length, len(f"¥{total_amount:,.2f}"))
        
        ws.column_dimensions[col_letter].width = min(max_length + 2, 35)
    
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    wb.save(temp_file.name)
    temp_file.close()
    
    return temp_file.name
