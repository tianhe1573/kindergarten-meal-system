# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 食材类别字典页面
对应设计文档 P12
"""

import streamlit as st
from db.database import SessionLocal
from dao.category_dao import CategoryDAO
from dao.food_dao import FoodDAO


def render():
    """渲染食材类别字典页面"""
    st.header("⚙ 食材类别字典")

    db = SessionLocal()
    try:
        # ===== 未分类食材列表 =====
        st.subheader("未分类食材")

        uncat_names = FoodDAO.get_unclassified_names(db, limit=15)
        if uncat_names:
            st.info(f"库存中还有 **{len(uncat_names)}** 种食材尚未分类，选择下方类别后点击「添加到分类」可将食材加入已选类别。")
            # 显示列表（按类别分组前的预览）
            cols = st.columns(3)
            for i, name in enumerate(uncat_names):
                with cols[i % 3]:
                    st.caption(f"• {name}")
        else:
            st.success("所有库存食材已分类完成！")

        st.divider()

        # ===== 类别列表 =====
        st.subheader("食材类别")

        categories = CategoryDAO.get_all(db)
        if categories:
            cat_data = []
            for c in categories:
                alert_text = f"≤{c.alert_threshold}" if c.alert_threshold > 0 else "不预警"
                cat_data.append({
                    "编号": c.id,
                    "类别名称": c.name,
                    "预警阈值": alert_text,
                    "单位示例": c.unit_examples or "-"
                })

            st.dataframe(cat_data, width='stretch', hide_index=True)

        st.divider()

        # ===== 食材名称库 =====
        st.subheader("食材名称库")

        # 筛选类别 - 增加"全部类别"选项
        cat_options = ["全部类别"] + ([c.name for c in categories] if categories else [])
        
        # Session state validation
        saved_cat = st.session_state.get("food_filter_category", "全部类别")
        if saved_cat not in cat_options:
            saved_cat = "全部类别"
        
        selected_cat = st.selectbox(
            "选择类别",
            options=cat_options,
            index=cat_options.index(saved_cat),
            key="food_filter_category"
        )

        # 获取类别ID (None表示全部类别)
        cat_id_val = next((c.id for c in categories if c.name == selected_cat), None) if selected_cat != "全部类别" else None

        # 添加食材功能区
        col_a, col_b = st.columns([3, 1])
        with col_a:
            if uncat_names:
                # 未分类食材下拉选择
                selected_uncat = st.selectbox(
                    "从未分类食材中添加",
                    options=[""] + uncat_names,
                    key="select_uncat_food",
                    help="选择一个未分类食材添加到当前类别"
                )
            else:
                selected_uncat = ""

        btn_col1, btn_col2 = st.columns([1, 1])
        with btn_col1:
            add_from_list = st.button(
                "✓ 添加到分类",
                key="add_to_category_btn",
                type="primary",
                disabled=not uncat_names or not selected_uncat
            )
        with btn_col2:
            add_new = st.button("+ 新建食材", key="add_new_food_btn")

        # 处理：从列表添加
        if add_from_list and selected_uncat:
            existing = FoodDAO.get_by_name(db, selected_uncat)
            if existing:
                FoodDAO.update(db, existing.id, category_id=cat_id_val)
            else:
                FoodDAO.create(db, name=selected_uncat, category_id=cat_id_val)
            st.success(f"已将「{selected_uncat}」添加到「{selected_cat}」")
            st.rerun()

        # 新建食材对话框 - 使用独立的 session_state 变量
        if "show_new_food_dialog" not in st.session_state:
            st.session_state.show_new_food_dialog = False

        # 初始化新建食材的默认分类
        if "new_food_default_category" not in st.session_state:
            st.session_state.new_food_default_category = cat_options[0] if cat_options else None

        if add_new:
            # 设置默认分类为当前筛选的分类
            st.session_state.new_food_default_category = selected_cat if selected_cat in cat_options else (cat_options[0] if cat_options else None)
            st.session_state.show_new_food_dialog = True

        if st.session_state.show_new_food_dialog:
            with st.expander("新建食材", expanded=True):
                new_food_name = st.text_input("食材名称", key="new_food_name_input")
                
                # 食材分类下拉选择，默认值为上方筛选的分类
                default_cat_idx = 0
                if st.session_state.new_food_default_category and st.session_state.new_food_default_category in cat_options:
                    default_cat_idx = cat_options.index(st.session_state.new_food_default_category)
                
                new_food_category = st.selectbox(
                    "食材分类",
                    options=cat_options,
                    index=default_cat_idx,
                    key="new_food_category_input"
                )
                
                new_food_unit = st.text_input("默认单位", value="斤", key="new_food_unit_input")

                c1, c2 = st.columns([1, 1])
                with c1:
                    if st.button("保存", key="save_new_food"):
                        if new_food_name:
                            # 使用新建食材表单中的分类
                            new_cat_id = next((c.id for c in categories if c.name == new_food_category), None)
                            if new_cat_id:
                                existing = FoodDAO.get_by_name(db, new_food_name)
                                if existing and existing.category_id:
                                    st.warning(f"「{new_food_name}」已在「{new_food_category}」类别中存在")
                                else:
                                    if existing:
                                        FoodDAO.update(db, existing.id, category_id=new_cat_id, default_unit=new_food_unit)
                                    else:
                                        FoodDAO.create(db, name=new_food_name, category_id=new_cat_id, unit=new_food_unit)
                                    st.success(f"已添加「{new_food_name}」到「{new_food_category}」")
                                    st.session_state.show_new_food_dialog = False
                                    st.rerun()
                            else:
                                st.warning("请确保已有食材分类，如没有请先添加分类")
                        else:
                            st.error("请输入食材名称")
                with c2:
                    if st.button("取消", key="cancel_new_food"):
                        st.session_state.show_new_food_dialog = False
                        st.rerun()

        # 食材列表
        if selected_cat == "全部类别":
            # 显示所有食材
            foods = FoodDAO.get_all(db)
            if foods:
                food_data = []
                for f in foods:
                    # 获取食材所属分类名称
                    cat_name = next((c.name for c in categories if c.id == f.category_id), "未分类")
                    food_data.append({
                        "编号": f.id,
                        "食材名称": f.name,
                        "分类": cat_name,
                        "默认单位": f.default_unit or "-",
                    })

                st.dataframe(food_data, width='stretch', hide_index=True)
            else:
                st.info("暂无食材数据")
        elif cat_id_val:
            foods = FoodDAO.get_by_category(db, cat_id_val)
            if foods:
                food_data = []
                for f in foods:
                    food_data.append({
                        "编号": f.id,
                        "食材名称": f.name,
                        "默认单位": f.default_unit or "-",
                    })

                st.dataframe(food_data, width='stretch', hide_index=True)
            else:
                st.info(f"「{selected_cat}」类别下暂无食材")
        else:
            st.warning("暂无分类数据，请先添加分类")

    finally:
        db.close()
