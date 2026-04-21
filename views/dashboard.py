# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 首页仪表盘（简化版）
"""

import streamlit as st
from datetime import date
from db.database import SessionLocal
from dao.budget_dao import BudgetDAO
from dao.inbound_dao import InboundDAO
from service.alert_service import AlertService
from service.data_clear_service import DataClearService


def render():
    """渲染首页仪表盘"""
    st.header("📊 首页仪表盘")

    canteen_id = st.session_state.get("canteen_id", 1)
    today = date.today()

    db = SessionLocal()
    try:
        # 顶部指标卡
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            today_inbound = InboundDAO.sum_amount(db, canteen_id, today.year, today.month)
            st.metric("今日入库", f"¥{today_inbound:.2f}")

        with col2:
            st.metric("今日出库", "¥0.00")

        with col3:
            # 查询当前有库存的食材数量
            from db.models import StockSnapshot
            stock_count = db.query(StockSnapshot).filter(
                StockSnapshot.canteen_id == canteen_id,
                StockSnapshot.current_stock > 0
            ).count()
            st.metric("当前库存", f"{stock_count} 项")

        with col4:
            budget = BudgetDAO.get(db, canteen_id, today.year, today.month)
            budget_amount = float(budget.total_budget) if budget and budget.total_budget else 0
            st.metric("本月预算", f"¥{budget_amount:,.0f}")

        st.divider()

        # 预警信息
        col_left, col_right = st.columns([1, 1])

        with col_left:
            st.subheader("⚠️ 预警信息")
            alerts = AlertService.check_all(db, canteen_id)

            if alerts["stock_low"]:
                st.error(f"🔴 库存不足：{len(alerts['stock_low'])} 项")
            elif alerts["expiry"]:
                st.warning(f"🟡 临期预警：{len(alerts['expiry'])} 项")
            elif alerts["budget"]:
                st.error(f"🔴 预算预警：{len(alerts['budget'])} 项")
            else:
                st.success("✅ 当前无预警")

        with col_right:
            st.subheader("💰 预算执行")

            if budget:
                spent = float(InboundDAO.sum_amount(db, canteen_id, today.year, today.month))
                total = float(budget.total_budget) if budget.total_budget else 0
                percent = (spent / total * 100) if total > 0 else 0

                st.metric("已使用", f"¥{spent:,.2f}")
                st.metric("月度预算", f"¥{total:,.2f}")
                st.progress(min(percent / 100, 1.0))
                st.write(f"使用比例：{percent:.1f}%")
                
                # 安全获取可选属性
                meal_std = budget.meal_standard if hasattr(budget, 'meal_standard') and budget.meal_standard else 15
                work_days = budget.working_days if hasattr(budget, 'working_days') and budget.working_days else 0
                est_students = budget.estimated_students if hasattr(budget, 'estimated_students') and budget.estimated_students else 0
                
                st.info(f"餐标：{meal_std} 元/人/天\n\n工作日：{work_days} 天\n\n预估人数：{est_students} 人")
            else:
                st.info("请先设置本月预算")

        st.divider()

        # 快捷操作
        st.subheader("📋 快捷操作")
        cols = st.columns(5)
        actions = ["📥 入库录入", "📤 出库录入", "📦 库存汇总", "💰 预算管理", "📋 报表中心"]
        for i, action in enumerate(actions):
            if cols[i].button(action, width='stretch'):
                st.session_state.current_page = action.split(" ")[1]
                st.rerun()

        # ===================== 清空数据功能（测试用） =====================
        st.divider()
        st.subheader("🧪 测试功能")

        # 显示当前数据统计
        with st.expander("📊 查看数据统计", expanded=False):
            stats = DataClearService.get_data_stats(db)
            if stats:
                st.write("**各表数据量：**")
                for table, count in stats.items():
                    st.write(f"  - {table}: {count} 条")
            else:
                st.info("暂无数据")

        # 清空数据按钮区域
        col_clear1, col_clear2, col_clear3 = st.columns([1, 1, 2])

        with col_clear1:
            # 清空业务数据（保留字典）
            if st.button("🗑️ 清空业务数据", type="secondary", use_container_width=True):
                with st.spinner("正在清空业务数据..."):
                    result = DataClearService.clear_business_only(db)
                    if result["success"]:
                        st.success(f"✅ {result['message']}")
                        # 显示删除的记录数
                        if result.get("rows_deleted"):
                            st.write("**已清空：**")
                            for table, count in result["rows_deleted"].items():
                                st.write(f"  - {table}: {count} 条")
                        st.rerun()
                    else:
                        st.error(f"❌ {result['message']}")

        with col_clear2:
            # 清空全部数据
            if st.button("⚠️ 清空全部数据", type="secondary", use_container_width=True):
                # 确认对话框
                st.warning("⚠️ 确定要清空全部数据吗？这将删除所有业务数据和字典数据！")
                col_confirm1, col_confirm2 = st.columns(2)
                with col_confirm1:
                    if st.button("✅ 确认清空", type="primary"):
                        with st.spinner("正在清空全部数据..."):
                            result = DataClearService.clear_all(db)
                            if result["success"]:
                                st.success(f"✅ {result['message']}")
                                if result.get("rows_deleted"):
                                    st.write("**已清空：**")
                                    for table, count in result["rows_deleted"].items():
                                        st.write(f"  - {table}: {count} 条")
                                st.rerun()
                            else:
                                st.error(f"❌ {result['message']}")
                with col_confirm2:
                    if st.button("❌ 取消"):
                        st.info("已取消操作")

        with col_clear3:
            st.caption("💡 **说明：**")
            st.caption("- **清空业务数据**：保留食材分类、供应商等字典数据")
            st.caption("- **清空全部数据**：包括所有数据（谨慎使用）")
            st.caption("- 食堂账号和系统设置不会被删除")

    finally:
        db.close()
