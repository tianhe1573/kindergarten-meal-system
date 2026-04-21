# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 预算管理页面
对应设计文档 P08，需求文档第十一章

功能：
- 预算设定（保存月度总预算）
- 预算执行（实时预警，含16日起预测算法）
- 每日采购趋势图
- 分类预算执行情况
- 月度对比表
"""

import streamlit as st
from datetime import date, timedelta
from decimal import Decimal
from collections import defaultdict

from db.database import SessionLocal
from db.models import HolidayData, Settings
from dao.budget_dao import BudgetDAO
from dao.inbound_dao import InboundDAO
from dao.category_dao import CategoryDAO
from service.alert_service import AlertService


# ------------------------------------------------------------------
# 工具函数
# ------------------------------------------------------------------
def get_working_days(year: int, month: int, canteen_id: int) -> int:
    """计算某月的法定工作日（总天数 - 节假日 - 周末）"""
    import calendar as cal
    db2 = SessionLocal()
    try:
        # 获取该月所有节假日
        holidays = db2.query(HolidayData).all()
        holiday_set = set()
        for h in holidays:
            if h.date.year == year and h.date.month == month:
                holiday_set.add(h.date.day)
    finally:
        db2.close()

    _, num_days = cal.monthrange(year, month)
    workday_count = 0
    for day in range(1, num_days + 1):
        wd = cal.weekday(year, month, day)  # 0=Mon, 6=Sun
        if wd < 5 and day not in holiday_set:
            workday_count += 1
    return workday_count


def get_daily_spending(year: int, month: int, canteen_id: int) -> dict:
    """获取每日采购金额 {day: amount}"""
    from db.models import InboundMain, InboundDetail
    db2 = SessionLocal()
    try:
        records = db2.query(InboundMain).join(InboundDetail).filter(
            InboundMain.canteen_id == canteen_id,
            InboundMain.inbound_date.between(
                date(year, month, 1),
                date(year, month, 12) + timedelta(days=31)
            )
        ).all()

        daily = defaultdict(float)
        for main in records:
            d = main.inbound_date.day
            for detail in main.details:
                daily[d] += float(detail.amount or 0)
        return dict(daily)
    finally:
        db2.close()


def get_category_spending(year: int, month: int, canteen_id: int) -> dict:
    """获取各分类已消耗金额 {category_name: amount}"""
    from db.models import InboundMain, InboundDetail
    db2 = SessionLocal()
    try:
        records = db2.query(InboundMain).join(InboundDetail).filter(
            InboundMain.canteen_id == canteen_id,
            InboundMain.inbound_date.between(
                date(year, month, 1),
                date(year, month, 12) + timedelta(days=31)
            )
        ).all()

        cat_spending = defaultdict(float)
        for main in records:
            for detail in main.details:
                cat_name = detail.category_id or "未分类"
                cat_spending[cat_name] += float(detail.amount or 0)
        return dict(cat_spending)
    finally:
        db2.close()


def get_actual_spent(year: int, month: int, canteen_id: int) -> float:
    """获取当月实际总采购额"""
    from db.models import InboundMain, InboundDetail
    db2 = SessionLocal()
    try:
        total = db2.query(InboundDetail).join(InboundMain).filter(
            InboundMain.canteen_id == canteen_id,
            InboundMain.inbound_date.between(
                date(year, month, 1),
                date(year, month, 12) + timedelta(days=31)
            )
        ).all()
        return sum(float(d.amount or 0) for d in total)
    finally:
        db2.close()


# ------------------------------------------------------------------
# 页面渲染
# ------------------------------------------------------------------
def render():
    st.header("💰 预算管理")

    canteen_id = st.session_state.get("canteen_id", 1)
    canteen_name = st.session_state.get("canteen_name", "幼儿食堂")
    today = date.today()
    current_year = today.year
    current_month = today.month

    db = SessionLocal()
    try:
        # ================================================================
        # 标签页
        # ================================================================
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📐 预算设定",
            "📊 预算执行",
            "📈 每日趋势",
            "📋 月度对比",
            "🏖 节假日与假期",
        ])

        # ================================================================
        # Tab1: 预算设定
        # ================================================================
        with tab1:
            st.subheader("📐 预算设定")

            # 年月选择 + 加载
            col_sel = st.columns([1, 1, 1, 1])
            with col_sel[0]:
                sel_year = st.selectbox(
                    "选择年份", range(2025, 2030),
                    index=current_year - 2025, key="budget_year"
                )
            with col_sel[1]:
                sel_month = st.selectbox(
                    "选择月份", range(1, 13), index=current_month - 1, key="budget_month"
                )
            with col_sel[2]:
                st.write("　")
                if st.button("加载预算", key="load_budget"):
                    st.rerun()

            # 读取该月预算
            budget = BudgetDAO.get(db, canteen_id, sel_year, sel_month)
            if budget:
                meal_standard = float(budget.meal_standard or 15)
                working_days = budget.working_days or 0
                estimated_students = budget.estimated_students or 0
                total_budget = float(budget.total_budget or 0)
                st.success(f"已加载 {sel_year}年{sel_month}月预算：¥{total_budget:,.2f}")
            else:
                meal_standard = 15.0
                working_days = get_working_days(sel_year, sel_month, canteen_id)
                estimated_students = 0
                total_budget = 0.0

            # 设定表单
            col1, col2 = st.columns(2)
            with col1:
                st.number_input(
                    "餐标（元/人/天）",
                    min_value=0.0, max_value=100.0,
                    value=float(meal_standard), step=0.5,
                    format="%.1f", key="budget_meal_std"
                )
                st.number_input(
                    "法定工作日（天）",
                    min_value=0, max_value=31,
                    value=working_days, step=1,
                    key="budget_workdays"
                )
            with col2:
                st.number_input(
                    "预估出勤人数（人）",
                    min_value=0, max_value=1000,
                    value=estimated_students, step=10,
                    key="budget_students"
                )
                calc_budget = (
                    st.session_state.get("budget_meal_std", 15) *
                    st.session_state.get("budget_workdays", working_days) *
                    st.session_state.get("budget_students", 0)
                )
                st.metric(
                    "月度总预算",
                    f"¥{calc_budget:,.2f}",
                    delta=f"约 {st.session_state.get('budget_students', 0)} 人"
                )

            if st.button("💾 保存预算设定", type="primary", key="save_budget"):
                BudgetDAO.save(
                    db, canteen_id, sel_year, sel_month,
                    meal_standard=Decimal(str(st.session_state.budget_meal_std)),
                    working_days=st.session_state.budget_workdays,
                    estimated_students=st.session_state.budget_students
                )
                st.success("预算设定已保存")
                st.rerun()

        # ================================================================
        # Tab2: 预算执行
        # ================================================================
        with tab2:
            st.subheader(f"📊 {current_year}年{current_month}月预算执行情况")

            # 获取当月预算
            budget = BudgetDAO.get(db, canteen_id, current_year, current_month)
            if not budget:
                st.info("请先在「预算设定」中设定本月预算")
                return

            total_budget = float(budget.total_budget or 0)
            actual_spent = get_actual_spent(current_year, current_month, canteen_id)
            working_days = budget.working_days or 0
            days_passed = today.day
            remaining_days = working_days - days_passed if working_days else 0
            daily_avg = actual_spent / days_passed if days_passed > 0 else 0
            predicted_total = daily_avg * working_days if working_days else 0
            remaining_budget = total_budget - actual_spent
            usage_pct = (actual_spent / total_budget * 100) if total_budget > 0 else 0

            # 预警判断（16日起预测）
            alert_msg = ""
            alert_style = "normal"
            if current_month == today.month and days_passed >= 16 and total_budget > 0:
                if predicted_total > total_budget:
                    over_amount = predicted_total - total_budget
                    alert_msg = f"⚠️ 预警：预测月末超支 ¥{over_amount:,.2f}（预测¥{predicted_total:,.2f} > 预算¥{total_budget:,.2f}）"
                    alert_style = "error"
                else:
                    alert_msg = f"✅ 预测月末结余 ¥{total_budget - predicted_total:,.2f}"

            # 关键指标卡片
            k1, k2, k3, k4 = st.columns(4)
            k1.metric(
                "月度总预算",
                f"¥{total_budget:,.2f}",
                delta=f"工作日 {working_days} 天"
            )
            k2.metric(
                "已消耗",
                f"¥{actual_spent:,.2f}",
                delta=f"{usage_pct:.1f}%" if total_budget > 0 else None,
                delta_color="inverse" if actual_spent > total_budget else "normal"
            )
            k3.metric(
                "剩余预算",
                f"¥{remaining_budget:,.2f}",
                delta=f"剩 {remaining_days} 天" if remaining_days > 0 else None
            )
            k4.metric(
                "预测月末",
                f"¥{predicted_total:,.2f}",
                delta=f"{'超支' if predicted_total > total_budget else '结余'} ¥{abs(total_budget - predicted_total):,.2f}" if days_passed >= 16 else "预测中（第16日起）"
            )

            # 预警提示
            if alert_msg:
                if alert_style == "error":
                    st.error(alert_msg)
                else:
                    st.success(alert_msg)

            # 进度条
            st.divider()
            pct_display = min(usage_pct, 100)
            color = "normal" if usage_pct < 80 else ("inverse" if usage_pct >= 100 else "off")
            st.progress(pct_display / 100, text=f"预算执行 {usage_pct:.1f}%")

            # 每日明细表
            st.divider()
            daily = get_daily_spending(current_year, current_month, canteen_id)
            if daily:
                st.write("**每日采购明细**")
                days_data = sorted(daily.items())
                total_check = sum(v for _, v in days_data)
                st.write(f"累计 {len(daily)} 天，共 ¥{total_check:,.2f}")

        # ================================================================
        # Tab3: 每日趋势
        # ================================================================
        with tab3:
            st.subheader(f"📈 {current_year}年{current_month}月每日采购趋势")

            if not budget or total_budget == 0:
                st.info("请先设定月度预算")
            else:
                daily_budget_line = total_budget / working_days if working_days else 0

                # 使用文本表格展示每日趋势
                daily = get_daily_spending(current_year, current_month, canteen_id)
                if daily:
                    import calendar
                    _, month_days = calendar.monthrange(current_year, current_month)

                    chart_data = []
                    cumulative = 0
                    for day in range(1, today.day + 1):
                        amount = daily.get(day, 0)
                        cumulative += amount
                        daily_avg_running = cumulative / day if day > 0 else 0
                        chart_data.append({
                            "日期": f"{day}日",
                            "采购额": amount,
                            "日均累计": daily_avg_running,
                            "日均预算": daily_budget_line,
                            "日均偏差": amount - daily_budget_line,
                        })

                    st.dataframe(
                        chart_data,
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "日期": st.column_config.TextColumn("日期", width=60),
                            "采购额": st.column_config.NumberColumn("采购额", format="%.2f", width=80),
                            "日均累计": st.column_config.NumberColumn("日均累计", format="%.2f", width=80),
                            "日均预算": st.column_config.NumberColumn("日均预算", format="%.2f", width=80),
                            "日均偏差": st.column_config.NumberColumn("日均偏差", format="%+.2f", width=80),
                        }
                    )

                    # 简单文字说明
                    above = sum(1 for d in chart_data if d["日均偏差"] > 0)
                    st.caption(
                        f"共 {today.day} 天，日均采购 ¥{daily_avg_running:.2f}，"
                        f"其中 {above} 天超出日均预算线（¥{daily_budget_line:.2f}）"
                    )
                else:
                    st.info("当月暂无入库数据")

        # ================================================================
        # Tab4: 月度对比
        # ================================================================
        with tab4:
            st.subheader("📋 月度预算对比")

            # 选择对比月份范围
            col_y1, col_y2 = st.columns(2)
            with col_y1:
                start_y = st.selectbox("起始年月", range(2025, 2030), index=0, key="compare_start_y")
            with col_y2:
                compare_months = st.slider(
                    "对比月数", min_value=3, max_value=12, value=6, step=1, key="compare_months_slider"
                )

            # 获取历史预算数据
            budgets = BudgetDAO.get_all(db, canteen_id=canteen_id, year=None)
            if budgets:
                compare_data = []
                for b in budgets[-compare_months:]:
                    spent = get_actual_spent(b.year, b.month, canteen_id)
                    total = float(b.total_budget or 0)
                    compare_data.append({
                        "月份": f"{b.year}年{b.month}月",
                        "预算人数": b.estimated_students or 0,
                        "工作日": b.working_days or 0,
                        "餐标": float(b.meal_standard or 0),
                        "月度预算": total,
                        "实际消耗": spent,
                        "执行率": f"{(spent/total*100):.1f}%" if total > 0 else "—",
                        "超/结余": total - spent,
                    })

                st.dataframe(
                    compare_data,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "月份": st.column_config.TextColumn("月份", width=80),
                        "预算人数": st.column_config.NumberColumn("预算人数", width=70),
                        "工作日": st.column_config.NumberColumn("工作日", width=60),
                        "餐标": st.column_config.NumberColumn("餐标", format="%.1f", width=50),
                        "月度预算": st.column_config.NumberColumn("月度预算", format="%.2f", width=90),
                        "实际消耗": st.column_config.NumberColumn("实际消耗", format="%.2f", width=90),
                        "执行率": st.column_config.TextColumn("执行率", width=60),
                        "超/结余": st.column_config.NumberColumn("超/结余", format="%.2f", width=80),
                    }
                )

                # 汇总
                if compare_data:
                    total_budget_sum = sum(r["月度预算"] for r in compare_data)
                    total_spent_sum = sum(r["实际消耗"] for r in compare_data)
                    st.caption(
                        f"合计：预算 ¥{total_budget_sum:,.2f}，"
                        f"实际 ¥{total_spent_sum:,.2f}，"
                        f"结余 ¥{total_budget_sum - total_spent_sum:,.2f}"
                    )
            else:
                st.info("暂无历史预算数据")

            # ========== 第5个标签页：节假日与假期 ==========
            with tab5:
                st.subheader("🏖 节假日与假期")
                
                # 1. 节假日数据同步
                col_sync1, col_sync2 = st.columns([1, 1])
                with col_sync1:
                    year = st.selectbox("选择年份", list(range(2025, 2031)), index=1)
                with col_sync2:
                    if st.button("🔄 同步节假日数据", use_container_width=True):
                        try:
                            from utils.holiday_sync import sync_holidays
                            result = sync_holidays(year)
                            st.success(f"✅ {year}年节假日同步完成！新增 {result['added']} 条")
                        except Exception as e:
                            st.error(f"同步失败：{str(e)}")
                
                # 2. 节假日列表展示
                holidays = db.query(HolidayData).filter(
                    HolidayData.date >= f"{year}-01-01",
                    HolidayData.date <= f"{year}-12-31"
                ).order_by(HolidayData.date).all()
                
                if holidays:
                    holiday_list = [f"{h.date} {h.description}({h.holiday_type or '平日'})" for h in holidays]
                    st.write(f"📅 **{year}年节假日列表**（共{len(holidays)}条）")
                    for h in holiday_list:
                        st.write(f"  • {h}")
                else:
                    st.info(f"📭 {year}年暂无节假日数据，点击上方「同步节假日数据」按钮获取")
                
                st.divider()
                
                # 3. 寒暑假设置
                st.write("**❄️ 暑假 / 🔥 寒假 设置**（设置后，预算预警在假期内自动跳过")
                
                # 读取已有设置
                settings = {s.key: s.value for s in db.query(Settings).all()}
                
                col_sum1, col_sum2 = st.columns([1, 1])
                with col_sum1:
                    s_start = st.date_input("暑假开始日期", 
                        value=datetime.strptime(settings.get("summer_vacation_start", ""), "%Y-%m-%d") if settings.get("summer_vacation_start") else date.today(),
                        key="summer_start", format="YYYY-MM-DD")
                with col_sum2:
                    s_end = st.date_input("暑假结束日期",
                        value=datetime.strptime(settings.get("summer_vacation_end", ""), "%Y-%m-%d") if settings.get("summer_vacation_end") else date.today(),
                        key="summer_end", format="YYYY-MM-DD")
                
                col_win1, col_win2 = st.columns([1, 1])
                with col_win1:
                    w_start = st.date_input("寒假开始日期",
                        value=datetime.strptime(settings.get("winter_vacation_start", ""), "%Y-%m-%d") if settings.get("winter_vacation_start") else date.today(),
                        key="winter_start", format="YYYY-MM-DD")
                with col_win2:
                    w_end = st.date_input("寒假结束日期",
                        value=datetime.strptime(settings.get("winter_vacation_end", ""), "%Y-%m-%d") if settings.get("winter_vacation_end") else date.today(),
                        key="winter_end", format="YYYY-MM-DD")
                
                if st.button("💾 保存假期设置", use_container_width=True):
                    settings_keys = {
                        "summer_vacation_start": s_start.strftime("%Y-%m-%d"),
                        "summer_vacation_end": s_end.strftime("%Y-%m-%d"),
                        "winter_vacation_start": w_start.strftime("%Y-%m-%d"),
                        "winter_vacation_end": w_end.strftime("%Y-%m-%d"),
                    }
                    for key, val in settings_keys.items():
                        existing = db.query(Settings).filter(Settings.key == key).first()
                        if existing:
                            existing.value = val
                        else:
                            db.add(Settings(key=key, value=val))
                    db.commit()
                    st.success("✅ 假期设置已保存！假期内预算预警将自动跳过")
    
    finally:
        db.close()
