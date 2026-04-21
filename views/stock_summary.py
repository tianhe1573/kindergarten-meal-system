# -*- coding: utf-8 -*-
import streamlit as st
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from db.database import SessionLocal
from db.models import StockSnapshot, InboundMain, InboundDetail, Food, Category
from dao.stock_dao import StockDAO
from dao.category_dao import CategoryDAO


# ------------------------------------------------------------------
# Excel 导出
# ------------------------------------------------------------------
def export_stock_excel(rows: list, canteen_name: str, year: int, month: int) -> BytesIO:
    """导出库存报表 Excel"""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"{year}年{month}月库存"

    headers = ["类别", "食材名称", "单位", "期初库存", "累计入库", "累计出库",
               "当前库存", "参考单价", "库存价值", "预警状态", "保质期至"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = Font(bold=True, size=11)
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.fill = PatternFill("solid", fgColor="D9E1F2")

    red_fill = PatternFill("solid", fgColor="FFB3B3")
    yellow_fill = PatternFill("solid", fgColor="FFFACD")

    for row_idx, row in enumerate(rows, 2):
        alert = row.get("预警状态", "")
        ws.cell(row=row_idx, column=1, value=row.get("类别", ""))
        ws.cell(row=row_idx, column=2, value=row.get("食材名称", ""))
        ws.cell(row=row_idx, column=3, value=row.get("单位", "斤"))
        ws.cell(row=row_idx, column=4, value=float(row.get("期初库存", 0)))
        ws.cell(row=row_idx, column=5, value=float(row.get("累计入库", 0)))
        ws.cell(row=row_idx, column=6, value=float(row.get("累计出库", 0)))
        ws.cell(row=row_idx, column=7, value=float(row.get("当前库存", 0)))
        ws.cell(row=row_idx, column=8, value=float(row.get("参考单价", 0)))
        ws.cell(row=row_idx, column=9, value=float(row.get("库存价值", 0)))
        ws.cell(row=row_idx, column=10, value=alert)
        ws.cell(row=row_idx, column=11, value=str(row.get("保质期至", "")))

        fill = red_fill if "库存不足" in alert else (yellow_fill if "临期" in alert else None)
        if fill:
            for col in range(1, 12):
                ws.cell(row=row_idx, column=col).fill = fill

    total_value = sum(row.get("库存价值", 0) for row in rows)
    last_row = len(rows) + 2
    ws.cell(row=last_row, column=1, value="合计")
    ws.cell(row=last_row, column=7, value=float(sum(row.get("当前库存", 0) for row in rows)))
    ws.cell(row=last_row, column=9, value=float(total_value))
    ws.cell(row=last_row, column=1).font = Font(bold=True)

    col_widths = [10, 20, 8, 12, 12, 12, 12, 12, 12, 16, 14]
    import openpyxl.utils
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


# ------------------------------------------------------------------
# 页面渲染
# ------------------------------------------------------------------
def render():
    st.header("📦 库存汇总")

    canteen_id = st.session_state.get("canteen_id", 1)
    canteen_name = st.session_state.get("canteen_name", "幼儿食堂")
    today = date.today()

    db = SessionLocal()
    try:
        # ---- 加载分类映射（用于筛选和显示）----
        categories = CategoryDAO.get_all(db)
        cat_name_map = {c.id: c.name for c in categories}
        cat_threshold_map = {c.id: c.alert_threshold for c in categories}

        # ---- 加载食材信息（id -> Food）----
        all_foods = db.query(Food).all()
        food_info_map = {f.name: f for f in all_foods}  # name -> Food

        # ---- 加载库存快照（找有数据的最近月份）----
        display_year, display_month = today.year, today.month
        snapshots = StockDAO.get_all_foods_with_stock(db, canteen_id, display_year, display_month)
        if not snapshots:
            latest = db.query(
                StockSnapshot.year, StockSnapshot.month
            ).filter(
                StockSnapshot.canteen_id == canteen_id
            ).order_by(
                StockSnapshot.year.desc(), StockSnapshot.month.desc()
            ).first()
            if latest:
                display_year, display_month = latest.year, latest.month
                snapshots = StockDAO.get_all_foods_with_stock(db, canteen_id, display_year, display_month)

        # ---- 查询临期食材（保质期 ≤ 90天）----
        alert_date = today + timedelta(days=90)
        near_expiry_q = db.query(InboundDetail.expiry_date, InboundDetail.food_name).join(
            InboundMain
        ).filter(
            InboundMain.canteen_id == canteen_id,
            InboundDetail.expiry_date.isnot(None),
            InboundDetail.expiry_date >= today,
            InboundDetail.expiry_date <= alert_date
        ).all()

        near_expiry_map = {}
        for food_name, expiry in near_expiry_q:
            existing = near_expiry_map.get(food_name)
            if existing is None or expiry < existing:
                near_expiry_map[food_name] = expiry

        # ---- 筛选条件 ----
        col1, col2, col3 = st.columns([1, 1, 1])
        with col1:
            # 添加"全部类别"选项
            cat_opts = ["全部类别"] + [c.name for c in categories]
            # 修复 session_state 缓存问题：确保当前值在选项中
            saved_cat = st.session_state.get("stock_filter_category", "全部类别")
            if saved_cat not in cat_opts:
                saved_cat = "全部类别"
            selected_cat = st.selectbox(
                "类别筛选", options=cat_opts, key="stock_filter_category"
            )
        with col2:
            alert_filter = st.selectbox(
                "预警筛选",
                ["全部", "仅库存不足", "仅临期"],
                key="stock_filter_alert"
            )
        with col3:
            st.write("　")
            if st.button("🔄 刷新数据", width='stretch'):
                st.rerun()

        # ---- 构建显示数据 ----
        display_data = []
        for snap in snapshots:
            food_info = food_info_map.get(snap.food_name)
            cat_id = snap.category_id
            cat_name = cat_name_map.get(cat_id, "未分类")
            cat_threshold = cat_threshold_map.get(cat_id, 0)

            current = float(snap.current_stock) if snap.current_stock else 0
            initial = float(snap.initial_stock) if snap.initial_stock else 0
            inbound = float(snap.total_inbound) if snap.total_inbound else 0
            outbound = float(snap.total_outbound) if snap.total_outbound else 0
            ref_price = float(snap.reference_price) if snap.reference_price else 0
            stock_val = float(snap.stock_value) if snap.stock_value else 0

            alert_status = ""
            expiry_status = ""

            if cat_threshold > 0 and current <= cat_threshold:
                alert_status = "⚠️ 库存不足"
            if current <= 0:
                alert_status = "⚠️ 库存不足"

            expiry_date_val = near_expiry_map.get(snap.food_name)
            if expiry_date_val:
                days_left = (expiry_date_val - today).days
                if days_left <= 90:
                    expiry_status = f"⚠️ 临期（剩{days_left}天）"

            row = {
                "类别": cat_name,
                "食材名称": snap.food_name,
                "单位": food_info.default_unit if food_info and food_info.default_unit else "斤",
                "期初库存": initial,
                "累计入库": inbound,
                "累计出库": outbound,
                "当前库存": current,
                "参考单价": ref_price,
                "库存价值": stock_val,
                "预警状态": alert_status,
                "保质期至": expiry_date_val.strftime("%Y-%m-%d") if expiry_date_val else "",
                "_alert": alert_status,
                "_expiry": expiry_status,
            }

            # 应用筛选
            if selected_cat != "全部类别" and cat_name != selected_cat:
                continue
            if alert_filter == "仅库存不足" and "库存不足" not in alert_status:
                continue
            if alert_filter == "仅临期" and not expiry_status:
                continue

            display_data.append(row)

        # 排序：库存不足优先
        def sort_key(r):
            if "库存不足" in r["_alert"]:
                return 0
            if r.get("_expiry"):
                return 1
            return 2

        display_data.sort(key=sort_key)

        # ---- 统计卡片 ----
        st.divider()
        total_items = len(display_data)
        low_stock_count = sum(1 for r in display_data if "库存不足" in r["_alert"])
        expiry_count = sum(1 for r in display_data if r.get("_expiry"))
        total_value = sum(r["库存价值"] for r in display_data)

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("食材种类", f"{total_items} 种")
        k2.metric("库存不足", f"{low_stock_count} 种", delta_color="inverse")
        k3.metric("临期货品", f"{expiry_count} 种", delta_color="normal")
        k4.metric("库存总价值", f"¥{total_value:,.2f}")

        st.divider()

        # ---- 库存表格（使用 Streamlit 原生组件）----
        if display_data:
            import pandas as pd

            df_display = pd.DataFrame([{
                "类别": r["类别"],
                "食材名称": r["食材名称"],
                "单位": r["单位"],
                "期初库存": round(r["期初库存"], 3),
                "累计入库": round(r["累计入库"], 3),
                "累计出库": round(r["累计出库"], 3),
                "当前库存": round(r["当前库存"], 3),
                "参考单价": round(r["参考单价"], 2),
                "库存价值": round(r["库存价值"], 2),
                "预警状态": r["预警状态"] or ("临期" if r.get("_expiry") else ""),
                "保质期至": r["保质期至"],
            } for r in display_data])

            st.dataframe(
                df_display,
                use_container_width=True,
                height=500,
                hide_index=True
            )

            st.caption("🟥 红色行 = 库存不足（粮油/调味品 ≤ 2）　🟨 黄色行 = 临期（距保质期 ≤ 90天）")

        else:
            st.info("暂无库存数据，请先录入入库单")

        st.divider()

        # ---- 期初库存设置 ----
        with st.expander("⚙️ 期初库存设置", expanded=False):
            st.write("手动调整指定食材的期初库存（通常在月初使用）")
            food_names = [s.food_name for s in snapshots]
            food_names.sort()
            if not food_names:
                st.info("当前无食材数据，请先录入入库单")
            else:
                ic1, ic2 = st.columns([2, 1])
                with ic1:
                    sel_food = st.selectbox("选择食材", food_names, key="init_stock_food")
                with ic2:
                    st.write("　")
                    if sel_food:
                        snap = next((s for s in snapshots if s.food_name == sel_food), None)
                        if snap:
                            st.write(f"当前期初：**{float(snap.initial_stock or 0):.3f}**")

                ic3, ic4 = st.columns([2, 1])
                with ic3:
                    new_init = st.number_input(
                        "新期初库存", min_value=0.0, value=0.0,
                        step=0.1, format="%.3f", key="new_init_stock"
                    )
                with ic4:
                    st.write("　")
                    if st.button("💾 保存期初库存", width='stretch', key="save_init_btn"):
                        if sel_food:
                            snap = next((s for s in snapshots if s.food_name == sel_food), None)
                            if snap:
                                StockDAO.set_initial_stock(
                                    db, canteen_id, sel_food, snap.category_id,
                                    today.year, today.month, Decimal(str(new_init))
                                )
                                st.success(f"已更新「{sel_food}」期初库存为 {new_init:.3f}")
                                st.rerun()

        st.divider()

        # ---- 导出 ----
        if display_data:
            excel_buf = export_stock_excel(display_data, canteen_name, today.year, today.month)
            st.download_button(
                label="📥 导出库存报表",
                data=excel_buf,
                file_name=f"库存报表_{canteen_name}_{today.year}年{today.month}月.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary"
            )

    finally:
        db.close()
