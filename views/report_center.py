# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 报表中心页面
对应需求文档 P1/P2 日报/周报/月报导出
"""

import streamlit as st
import pandas as pd
from datetime import date, timedelta, datetime
from decimal import Decimal
from db.database import SessionLocal
from dao.inbound_dao import InboundDAO
from dao.outbound_dao import OutboundDAO
from dao.budget_dao import BudgetDAO
from dao.stock_dao import StockDAO
from dao.category_dao import CategoryDAO
from dao.food_dao import FoodDAO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import tempfile
from io import BytesIO


def render():
    """渲染报表中心页面"""
    st.header("📋 报表中心")

    canteen_id = st.session_state.get("canteen_id", 1)

    # Tab切换
    tab1, tab2, tab3 = st.tabs(["日报", "周报", "月报"])

    db = SessionLocal()
    try:
        # === 日报 ===
        with tab1:
            st.subheader("日报")

            report_date = st.date_input("选择日期", value=date.today(), key="daily_report_date", format="YYYY/MM/DD")

            if st.button("生成日报", type="primary", key="gen_daily"):
                with st.spinner("生成中..."):
                    daily_data = generate_daily_report(db, canteen_id, report_date)
                    st.session_state.daily_report_data = daily_data

            if st.session_state.get("daily_report_data"):
                data = st.session_state.daily_report_data

                st.write(f"### {report_date} 日报")

                # 入库明细
                st.write("**入库明细**")
                if data["inbound_details"]:
                    df_in = pd.DataFrame(data["inbound_details"])
                    st.dataframe(df_in, width='stretch', hide_index=True)
                else:
                    st.info("当日无入库记录")

                # 出库明细
                st.write("**出库明细**")
                if data["outbound_details"]:
                    df_out = pd.DataFrame(data["outbound_details"])
                    st.dataframe(df_out, width='stretch', hide_index=True)
                else:
                    st.info("当日无出库记录")

                # 汇总
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("入库总金额", f"¥{data['total_inbound']:,.2f}")
                with col2:
                    st.metric("出库总金额", f"¥{data['total_outbound']:,.2f}")
                with col3:
                    st.metric("净出入库", f"¥{data['total_inbound'] - data['total_outbound']:,.2f}")

                # 导出
                excel_file = create_daily_excel(data, report_date)
                if excel_file:
                    st.download_button(
                        label="📥 导出日报Excel",
                        data=excel_file,
                        file_name=f"日报_{report_date}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="download_daily"
                    )

        # === 周报 ===
        with tab2:
            st.subheader("周报")
            
            st.info("显示本周数据，支持手动导出")
            
            today = date.today()
            week_start = today - timedelta(days=today.weekday())
            week_end = week_start + timedelta(days=6)
            
            st.write(f"**本周：{week_start} 至 {week_end}**")
            
            # 显示方式选择
            weekly_display_mode = st.radio(
                "显示方式",
                options=["a: 按加权平均合并显示", "b: 分批显示"],
                index=0,
                horizontal=True,
                key="weekly_report_display_mode"
            )
            weekly_mode_value = "weighted_avg" if weekly_display_mode.startswith("a") else "by_batch"
            
            if st.button("生成周报", type="primary", key="gen_weekly"):
                with st.spinner("生成中..."):
                    weekly_data = generate_weekly_report(db, canteen_id, week_start, week_end, weekly_mode_value)
                    st.session_state.weekly_report_data = weekly_data

            if st.session_state.get("weekly_report_data"):
                data = st.session_state.weekly_report_data

                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("入库总额", f"¥{data['total_inbound']:,.2f}")
                with col2:
                    st.metric("出库总额", f"¥{data['total_outbound']:,.2f}")
                with col3:
                    st.metric("入库笔数", f"{data['inbound_count']} 笔")
                with col4:
                    st.metric("出库笔数", f"{data['outbound_count']} 笔")

                # 按日汇总
                if data.get("daily_summary"):
                    st.write("**每日汇总**")
                    df_daily = pd.DataFrame(data["daily_summary"])
                    st.dataframe(df_daily, width='stretch', hide_index=True)

                # 导出
                excel_file = create_weekly_excel(data, week_start, week_end)
                if excel_file:
                    st.download_button(
                        label="📥 导出周报Excel",
                        data=excel_file,
                        file_name=f"周报_{week_start}_{week_end}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="download_weekly"
                    )

        # === 月报 ===
        with tab3:
            st.subheader("月报")

            col1, col2 = st.columns([1, 1])
            with col1:
                year = st.selectbox("年份", range(2025, 2030), index=date.today().year - 2025, key="monthly_report_year")
            with col2:
                month = st.selectbox("月份", range(1, 13), index=date.today().month - 1, key="monthly_report_month")

            # 显示方式选择
            display_mode = st.radio(
                "显示方式",
                options=["a: 按加权平均合并显示", "b: 分批显示"],
                index=0,
                horizontal=True,
                key="monthly_report_display_mode"
            )
            display_mode_value = "weighted_avg" if display_mode.startswith("a") else "by_batch"

            if st.button("生成月报", type="primary", key="gen_monthly"):
                with st.spinner("生成中..."):
                    monthly_data = generate_monthly_report(db, canteen_id, year, month, display_mode_value)
                    st.session_state.monthly_report_data = monthly_data

            if st.session_state.get("monthly_report_data"):
                data = st.session_state.monthly_report_data

                st.write(f"### {year}年{month}月进销存台账")

                # 显示表格
                if data.get("data"):
                    df = pd.DataFrame(data["data"])
                    # 格式化数值列
                    for col in ["原始数量", "原始单价", "原始总价", "入库数量", "入库单价", "入库总价",
                               "出库数量", "出库单价", "出库总价", "现有数量", "现有单价", "现有总价"]:
                        if col in df.columns:
                            df[col] = df[col].round(2)
                    st.dataframe(df, width='stretch', hide_index=True, height=600)

                # 导出
                excel_file = create_monthly_excel(data, year, month)
                if excel_file:
                    st.download_button(
                        label="📥 导出月报Excel",
                        data=excel_file,
                        file_name=f"月报_{year}年{month}月.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="download_monthly"
                    )

    finally:
        db.close()


def generate_daily_report(db, canteen_id: int, report_date: date) -> dict:
    """生成日报数据"""
    inbound_mains = InboundDAO.get_by_date(db, report_date, canteen_id)
    outbound_mains = OutboundDAO.get_by_date(db, report_date, canteen_id)

    inbound_details = []
    total_inbound = 0
    for main in inbound_mains:
        for detail in main.details:
            inbound_details.append({
                "单据号": main.doc_no,
                "供应商": main.supplier.name if main.supplier else "-",
                "食材名称": detail.food_name,
                "单位": detail.unit,
                "数量": float(detail.quantity),
                "单价": float(detail.unit_price),
                "金额": float(detail.amount)
            })
            total_inbound += float(detail.amount)

    outbound_details = []
    total_outbound = 0
    for main in outbound_mains:
        for detail in main.details:
            outbound_details.append({
                "单据号": main.doc_no,
                "食材名称": detail.food_name,
                "单位": detail.unit,
                "数量": float(detail.quantity),
                "单价": float(detail.unit_price),
                "金额": float(detail.amount),
                "领用人": detail.receiver or "-"
            })
            total_outbound += float(detail.amount)

    return {
        "inbound_details": inbound_details,
        "outbound_details": outbound_details,
        "total_inbound": total_inbound,
        "total_outbound": total_outbound
    }


def generate_weekly_report(db, canteen_id: int, week_start: date, week_end: date, display_mode: str = "weighted_avg") -> dict:
    """生成周报数据
    
    Args:
        display_mode: "weighted_avg" 按加权平均合并显示
                      "by_batch" 分批显示（同一食材多行）
    """
    total_inbound = 0
    total_outbound = 0
    inbound_count = 0
    outbound_count = 0
    daily_summary = []

    current = week_start
    while current <= week_end:
        day_in = InboundDAO.sum_amount(db, canteen_id, current.year, current.month)
        # 简化：用月度累计 / 天数估算（实际应该按日查询）
        inbound_mains = InboundDAO.get_by_date(db, current, canteen_id)
        day_in_actual = sum(float(d.amount) for main in inbound_mains for d in main.details)

        outbound_mains = OutboundDAO.get_by_date(db, current, canteen_id)
        day_out_actual = sum(float(d.amount) for main in outbound_mains for d in main.details)

        daily_summary.append({
            "日期": current.strftime("%Y-%m-%d"),
            "入库金额": day_in_actual,
            "出库金额": day_out_actual
        })

        total_inbound += day_in_actual
        total_outbound += day_out_actual
        inbound_count += len(inbound_mains)
        outbound_count += len(outbound_mains)

        current += timedelta(days=1)

    return {
        "total_inbound": total_inbound,
        "total_outbound": total_outbound,
        "inbound_count": inbound_count,
        "outbound_count": outbound_count,
        "daily_summary": daily_summary
    }


def generate_monthly_report(db, canteen_id: int, year: int, month: int, display_mode: str = "weighted_avg") -> dict:
    """生成月报数据 - 按15列进销存台账格式

    Args:
        display_mode: "weighted_avg" 按加权平均合并显示
                      "by_batch" 分批显示（同一食材多行）
    """
    from datetime import date
    from decimal import Decimal

    # 计算月份范围
    if month == 12:
        next_year, next_month = year + 1, 1
    else:
        next_year, next_month = year, month + 1

    # 获取上月最后一天的库存作为原始库存
    prev_month = month - 1
    prev_year = year
    if prev_month == 0:
        prev_month = 12
        prev_year = year - 1

    # 获取所有食材
    foods = FoodDAO.get_all(db)
    food_unit_map = {f.name: f.default_unit for f in foods}

    # 获取本月入库明细
    inbound_mains = InboundDAO.get_by_month(db, year, month, canteen_id)

    # 获取本月出库明细
    outbound_mains = OutboundDAO.get_by_month(db, year, month, canteen_id)

    # 获取上月库存快照
    from db.models import StockSnapshot
    snapshot = db.query(StockSnapshot).filter(
        StockSnapshot.canteen_id == canteen_id,
        StockSnapshot.year == prev_year,
        StockSnapshot.month == prev_month
    ).first()

    beginning_inventory = {}
    if snapshot and snapshot.details:
        for detail in snapshot.details:
            beginning_inventory[detail.food_name] = {
                "quantity": float(detail.quantity),
                "unit_price": float(detail.unit_price),
                "amount": float(detail.amount)
            }

    if display_mode == "by_batch":
        # === 分批显示模式 ===
        report_data = []

        # 1. 原始库存 - 每个快照明细一行
        if snapshot and snapshot.details:
            for detail in snapshot.details:
                fname = detail.food_name
                unit = food_unit_map.get(fname, "斤")
                report_data.append({
                    "品名": fname,
                    "单位": unit,
                    "原始数量": float(detail.quantity),
                    "原始单价": float(detail.unit_price),
                    "原始总价": float(detail.amount),
                    "入库数量": 0,
                    "入库单价": 0,
                    "入库总价": 0,
                    "出库数量": 0,
                    "出库单价": 0,
                    "出库总价": 0,
                    "现有数量": float(detail.quantity),
                    "现有单价": float(detail.unit_price),
                    "现有总价": float(detail.amount),
                    "备注": "上月结余",
                    "来源": "原始库存"
                })

        # 2. 入库记录 - 每个入库明细一行
        for main in inbound_mains:
            for detail in main.details:
                fname = detail.food_name
                unit = food_unit_map.get(fname, "斤")
                qty = float(detail.quantity)
                price = float(detail.unit_price)
                amt = float(detail.amount)
                report_data.append({
                    "品名": fname,
                    "单位": unit,
                    "原始数量": 0,
                    "原始单价": 0,
                    "原始总价": 0,
                    "入库数量": qty,
                    "入库单价": price,
                    "入库总价": amt,
                    "出库数量": 0,
                    "出库单价": 0,
                    "出库总价": 0,
                    "现有数量": qty,
                    "现有单价": price,
                    "现有总价": amt,
                    "备注": f"{main.inbound_date} {main.doc_no}",
                    "来源": "入库"
                })

        # 3. 出库记录 - 每个出库明细一行
        for main in outbound_mains:
            for detail in main.details:
                fname = detail.food_name
                unit = food_unit_map.get(fname, "斤")
                qty = float(detail.quantity)
                price = float(detail.unit_price)
                amt = float(detail.amount)
                report_data.append({
                    "品名": fname,
                    "单位": unit,
                    "原始数量": 0,
                    "原始单价": 0,
                    "原始总价": 0,
                    "入库数量": 0,
                    "入库单价": 0,
                    "入库总价": 0,
                    "出库数量": qty,
                    "出库单价": price,
                    "出库总价": amt,
                    "现有数量": -qty,
                    "现有单价": price,
                    "现有总价": -amt,
                    "备注": f"{main.outbound_date} {main.doc_no}",
                    "来源": "出库"
                })

        # 4. 按品名和来源排序
        def sort_key(item):
            return (item["品名"],
                    {"原始库存": 0, "入库": 1, "出库": 2}.get(item["来源"], 3),
                    item.get("备注", ""))

        report_data.sort(key=sort_key)

        # 5. 计算每种食材的期末库存汇总（用于备注栏显示）
        food_end_qty = {}
        for item in report_data:
            fname = item["品名"]
            if fname not in food_end_qty:
                food_end_qty[fname] = {"begin": 0, "in": 0, "out": 0}
            if item["来源"] == "原始库存":
                food_end_qty[fname]["begin"] += item["原始数量"]
            elif item["来源"] == "入库":
                food_end_qty[fname]["in"] += item["入库数量"]
            elif item["来源"] == "出库":
                food_end_qty[fname]["out"] += item["出库数量"]

        # 更新备注为期末汇总
        for item in report_data:
            if item["来源"] != "原始库存":
                fname = item["品名"]
                end_qty = food_end_qty[fname]["begin"] + food_end_qty[fname]["in"] - food_end_qty[fname]["out"]
                item["备注"] = f"期末结存: {end_qty:.2f}{item['单位']}"

        return {
            "data": report_data,
            "year": year,
            "month": month,
            "display_mode": display_mode
        }

    else:
        # === 加权平均合并模式 ===
        inbound_by_food = {}
        for main in inbound_mains:
            for detail in main.details:
                fname = detail.food_name
                if fname not in inbound_by_food:
                    inbound_by_food[fname] = {"quantity": 0, "amount": 0, "unit_price": 0}
                inbound_by_food[fname]["quantity"] += float(detail.quantity)
                inbound_by_food[fname]["amount"] += float(detail.amount)

        # 计算平均单价
        for fname, data in inbound_by_food.items():
            if data["quantity"] > 0:
                data["unit_price"] = data["amount"] / data["quantity"]

        outbound_by_food = {}
        for main in outbound_mains:
            for detail in main.details:
                fname = detail.food_name
                if fname not in outbound_by_food:
                    outbound_by_food[fname] = {"quantity": 0, "amount": 0, "unit_price": 0}
                outbound_by_food[fname]["quantity"] += float(detail.quantity)
                outbound_by_food[fname]["amount"] += float(detail.amount)

        # 计算平均单价
        for fname, data in outbound_by_food.items():
            if data["quantity"] > 0:
                data["unit_price"] = data["amount"] / data["quantity"]

        # 收集所有食材名称
        all_foods = set()
        all_foods.update(food.name for food in foods)
        all_foods.update(beginning_inventory.keys())
        all_foods.update(inbound_by_food.keys())
        all_foods.update(outbound_by_food.keys())

        # 构建报表数据
        report_data = []
        for food_name in sorted(all_foods):
            begin_data = beginning_inventory.get(food_name, {"quantity": 0, "unit_price": 0, "amount": 0})
            in_data = inbound_by_food.get(food_name, {"quantity": 0, "unit_price": 0, "amount": 0})
            out_data = outbound_by_food.get(food_name, {"quantity": 0, "unit_price": 0, "amount": 0})

            end_quantity = begin_data["quantity"] + in_data["quantity"] - out_data["quantity"]
            end_amount = begin_data["amount"] + in_data["amount"] - out_data["amount"]
            end_unit_price = end_amount / end_quantity if end_quantity > 0 else 0

            unit = food_unit_map.get(food_name, "斤")

            report_data.append({
                "品名": food_name,
                "单位": unit,
                "原始数量": begin_data["quantity"],
                "原始单价": begin_data["unit_price"],
                "原始总价": begin_data["amount"],
                "入库数量": in_data["quantity"],
                "入库单价": in_data["unit_price"],
                "入库总价": in_data["amount"],
                "出库数量": out_data["quantity"],
                "出库单价": out_data["unit_price"],
                "出库总价": out_data["amount"],
                "现有数量": end_quantity,
                "现有单价": end_unit_price,
                "现有总价": end_amount,
                "备注": "",
                "来源": "合并"
            })

        return {
            "data": report_data,
            "year": year,
            "month": month,
            "display_mode": display_mode
        }


def create_daily_excel(data: dict, report_date: date) -> bytes:
    """创建日报Excel"""
    wb = Workbook()
    ws = wb.active
    ws.title = "日报"

    # 标题
    ws.merge_cells('A1:G1')
    ws['A1'] = f"小苹果幼儿园食堂管理系统 - 日报 ({report_date})"
    ws['A1'].font = Font(bold=True, size=14)
    ws['A1'].alignment = Alignment(horizontal='center')

    # 入库部分
    ws['A3'] = "入库明细"
    ws['A3'].font = Font(bold=True)

    if data["inbound_details"]:
        headers = ["单据号", "供应商", "食材名称", "单位", "数量", "单价", "金额"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=4, column=col, value=h).font = Font(bold=True)
        for row_idx, item in enumerate(data["inbound_details"], 5):
            for col_idx, key in enumerate(headers, 1):
                ws.cell(row=row_idx, column=col_idx, value=item.get(key, ""))
    else:
        ws['A4'] = "无入库记录"

    # 出库部分
    start_row = 5 + len(data["inbound_details"]) + 2
    ws.cell(row=start_row, column=1, value="出库明细").font = Font(bold=True)

    if data["outbound_details"]:
        headers = ["单据号", "食材名称", "单位", "数量", "单价", "金额", "领用人"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=start_row + 1, column=col, value=h).font = Font(bold=True)
        for row_idx, item in enumerate(data["outbound_details"], start_row + 2):
            for col_idx, key in enumerate(headers, 1):
                ws.cell(row=row_idx, column=col_idx, value=item.get(key, ""))
    else:
        ws.cell(row=start_row + 1, column=1, value="无出库记录")

    # 汇总
    summary_row = start_row + len(data["outbound_details"]) + 3
    ws.cell(row=summary_row, column=1, value="汇总").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=1, value=f"入库总额：¥{data['total_inbound']:,.2f}")
    ws.cell(row=summary_row + 2, column=1, value=f"出库总额：¥{data['total_outbound']:,.2f}")

    # 保存到bytes
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def create_weekly_excel(data: dict, week_start: date, week_end: date) -> bytes:
    """创建周报Excel"""
    wb = Workbook()
    ws = wb.active
    ws.title = "周报"

    ws.merge_cells('A1:D1')
    ws['A1'] = f"小苹果幼儿园食堂 - 周报 ({week_start} 至 {week_end})"
    ws['A1'].font = Font(bold=True, size=14)

    # 汇总
    ws['A3'] = "本周汇总"
    ws['A3'].font = Font(bold=True)
    ws['A4'] = f"入库总额：¥{data['total_inbound']:,.2f}"
    ws['A5'] = f"出库总额：¥{data['total_outbound']:,.2f}"
    ws['A6'] = f"入库笔数：{data['inbound_count']} 笔"
    ws['A7'] = f"出库笔数：{data['outbound_count']} 笔"

    # 每日明细
    if data.get("daily_summary"):
        ws['A9'] = "每日明细"
        ws['A9'].font = Font(bold=True)
        headers = ["日期", "入库金额", "出库金额"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=10, column=col, value=h).font = Font(bold=True)
        for row_idx, item in enumerate(data["daily_summary"], 11):
            ws.cell(row=row_idx, column=1, value=item["日期"])
            ws.cell(row=row_idx, column=2, value=item["入库金额"])
            ws.cell(row=row_idx, column=3, value=item["出库金额"])

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def create_monthly_excel(data: dict, year: int, month: int) -> bytes:
    """创建月报Excel - 15列进销存台账格式"""
    wb = Workbook()
    ws = wb.active
    ws.title = "月报"

    # 标题行：1月教师进销存台账记录表
    ws.merge_cells('A1:O1')
    ws['A1'] = f"{year}月进销存台账记录表"
    ws['A1'].font = Font(bold=True, size=14)
    ws['A1'].alignment = Alignment(horizontal='center')

    # 主表头（第2行）
    headers_main = ["品名", "单位", "原始库存", "", "", "入库记录", "", "", "出库记录", "", "", "现有库存", "", "", "备注"]
    for col, h in enumerate(headers_main, 1):
        if h:
            ws.cell(row=2, column=col, value=h)
            ws.cell(row=2, column=col).font = Font(bold=True)

    # 子表头（第3行）
    headers_sub = [
        "品名", "单位",
        "数量", "单价", "总价",
        "数量", "单价", "总价",
        "数量", "单价", "总价",
        "数量", "单价", "总价",
        "备注"
    ]
    for col, h in enumerate(headers_sub, 1):
        ws.cell(row=3, column=col, value=h)
        ws.cell(row=3, column=col).font = Font(bold=True)

    # 合并表头单元格
    ws.merge_cells('C2:E2')  # 原始库存
    ws.merge_cells('F2:H2')  # 入库记录
    ws.merge_cells('I2:K2')  # 出库记录
    ws.merge_cells('L2:N2')  # 现有库存

    # 写入数据
    row_idx = 4
    total_begin_qty = 0
    total_begin_amt = 0
    total_in_qty = 0
    total_in_amt = 0
    total_out_qty = 0
    total_out_amt = 0
    total_end_qty = 0
    total_end_amt = 0

    for item in data.get("data", []):
        ws.cell(row=row_idx, column=1, value=item["品名"])
        ws.cell(row=row_idx, column=2, value=item["单位"])

        ws.cell(row=row_idx, column=3, value=item["原始数量"])
        ws.cell(row=row_idx, column=4, value=item["原始单价"])
        ws.cell(row=row_idx, column=5, value=item["原始总价"])

        ws.cell(row=row_idx, column=6, value=item["入库数量"])
        ws.cell(row=row_idx, column=7, value=item["入库单价"])
        ws.cell(row=row_idx, column=8, value=item["入库总价"])

        ws.cell(row=row_idx, column=9, value=item["出库数量"])
        ws.cell(row=row_idx, column=10, value=item["出库单价"])
        ws.cell(row=row_idx, column=11, value=item["出库总价"])

        ws.cell(row=row_idx, column=12, value=item["现有数量"])
        ws.cell(row=row_idx, column=13, value=item["现有单价"])
        ws.cell(row=row_idx, column=14, value=item["现有总价"])

        ws.cell(row=row_idx, column=15, value=item.get("备注", ""))

        # 累计合计
        total_begin_qty += item["原始数量"]
        total_begin_amt += item["原始总价"]
        total_in_qty += item["入库数量"]
        total_in_amt += item["入库总价"]
        total_out_qty += item["出库数量"]
        total_out_amt += item["出库总价"]
        total_end_qty += item["现有数量"]
        total_end_amt += item["现有总价"]

        row_idx += 1

    # 写入合计行
    ws.cell(row=row_idx, column=1, value="合计")
    ws.cell(row=row_idx, column=1).font = Font(bold=True)
    ws.cell(row=row_idx, column=3, value=total_begin_qty)
    ws.cell(row=row_idx, column=3).font = Font(bold=True)
    ws.cell(row=row_idx, column=4, value="")
    ws.cell(row=row_idx, column=5, value=total_begin_amt)
    ws.cell(row=row_idx, column=5).font = Font(bold=True)
    ws.cell(row=row_idx, column=6, value=total_in_qty)
    ws.cell(row=row_idx, column=6).font = Font(bold=True)
    ws.cell(row=row_idx, column=7, value="")
    ws.cell(row=row_idx, column=8, value=total_in_amt)
    ws.cell(row=row_idx, column=8).font = Font(bold=True)
    ws.cell(row=row_idx, column=9, value=total_out_qty)
    ws.cell(row=row_idx, column=9).font = Font(bold=True)
    ws.cell(row=row_idx, column=10, value="")
    ws.cell(row=row_idx, column=11, value=total_out_amt)
    ws.cell(row=row_idx, column=11).font = Font(bold=True)
    ws.cell(row=row_idx, column=12, value=total_end_qty)
    ws.cell(row=row_idx, column=12).font = Font(bold=True)
    ws.cell(row=row_idx, column=13, value="")
    ws.cell(row=row_idx, column=14, value=total_end_amt)
    ws.cell(row=row_idx, column=14).font = Font(bold=True)

    # 设置列宽
    col_widths = [20, 8, 10, 10, 12, 10, 10, 12, 10, 10, 12, 10, 10, 12, 10]
    for col, width in enumerate(col_widths, 1):
        ws.column_dimensions[chr(64 + col)].width = width

    # 保存到bytes
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
