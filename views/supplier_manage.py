# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 供应商管理页面
对应设计文档 P10
"""

import streamlit as st
from datetime import date
from sqlalchemy import text
from db.database import SessionLocal
from dao.supplier_dao import SupplierDAO


def render():
    """渲染供应商管理页面"""
    st.header("⚙ 供应商管理")

    db = SessionLocal()
    try:
        # 新增供应商按钮
        if st.button("➕ 新增供应商", type="primary"):
            st.session_state.show_supplier_dialog = True

        # 新增供应商对话框
        if st.session_state.get("show_supplier_dialog", False):
            with st.expander("新增供应商", expanded=True):
                new_name = st.text_input("供应商名称", key="new_supplier_name")
                new_phone = st.text_input("联系电话", key="new_supplier_phone")
                new_address = st.text_input("联系地址", key="new_supplier_address")

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("保存", key="save_new_supplier"):
                        if not new_name:
                            st.error("请输入供应商名称")
                        else:
                            try:
                                SupplierDAO.create(db, name=new_name, phone=new_phone, address=new_address)
                                st.success(f"供应商「{new_name}」已添加")
                                st.session_state.show_supplier_dialog = False
                                st.rerun()
                            except Exception as e:
                                st.error(f"添加失败：{str(e)}")
                with col2:
                    if st.button("取消", key="cancel_new_supplier"):
                        st.session_state.show_supplier_dialog = False
                        st.rerun()

        st.divider()

        # 供应商列表
        suppliers = SupplierDAO.get_all(db)
        if suppliers:
            supplier_data = []
            for s in suppliers:
                status_display = "✅ 有效" if s.status == "active" else "📋 历史"
                supplier_data.append({
                    "编号": s.id,
                    "名称": s.name,
                    "电话": s.phone or "-",
                    "地址": s.address or "-",
                    "状态": status_display,
                    "创建时间": s.created_at.strftime("%Y-%m-%d") if s.created_at else "-"
                })

            st.dataframe(
                supplier_data,
                width='stretch',
                hide_index=True
            )


            # 操作区域
            st.subheader("操作")

            col_op1, col_op2, col_op3 = st.columns(3)
            with col_op1:
                edit_id = st.number_input("选择供应商ID", min_value=1, step=1, key="edit_supplier_id")
            with col_op2:
                if st.button("编辑", key="edit_supplier_btn"):
                    if edit_id:
                        supplier = SupplierDAO.get_by_id(db, edit_id)
                        if supplier:
                            st.session_state.edit_supplier = supplier
                            st.session_state.editing_supplier = True
                        else:
                            st.error(f"未找到 ID={edit_id} 的供应商")
                    else:
                        st.warning("请输入供应商ID")
            with col_op3:
                st.caption("设为历史：停用供应商但保留记录")
                if st.button("设为历史", key="set_hist_supplier_btn"):
                    try:
                        SupplierDAO.set_historical(db, edit_id)
                        st.success(f"供应商 ID={edit_id} 已设为历史")
                        st.rerun()
                    except Exception as e:
                        st.error(f"操作失败：{str(e)}")

            # 编辑表单
            if st.session_state.get("editing_supplier"):
                supplier = st.session_state.edit_supplier
                st.divider()
                st.subheader("编辑供应商")
                with st.form(key="edit_supplier_form"):
                    new_name = st.text_input("供应商名称", value=supplier.name, key="edit_sname")
                    new_phone = st.text_input("联系电话", value=supplier.phone or "", key="edit_sphone")
                    new_addr = st.text_input("地址", value=supplier.address or "", key="edit_saddr")
                    col_save, col_cancel = st.columns(2)
                    with col_save:
                        if st.form_submit_button("💾 保存修改", type="primary"):
                            SupplierDAO.update(db, edit_id, name=new_name, phone=new_phone, address=new_addr)
                            db.commit()
                            st.success(f"供应商\"{new_name}\"已更新")
                            st.session_state.editing_supplier = False
                            del st.session_state.edit_supplier
                            st.rerun()
                    with col_cancel:
                        if st.form_submit_button("取消"):
                            st.session_state.editing_supplier = False
                            if "edit_supplier" in st.session_state:
                                del st.session_state.edit_supplier
                            st.rerun()

            # 变更记录
            with st.expander("📋 供应商变更记录"):
                logs = SupplierDAO.get_change_logs(db)
                if logs:
                    for log in logs:
                        old_name = db.execute(
                            text("SELECT name FROM supplier WHERE id = :id"),
                            {"id": log.old_supplier_id}
                        ).scalar() or "-"
                        new_name = db.execute(
                            text("SELECT name FROM supplier WHERE id = :id"),
                            {"id": log.new_supplier_id}
                        ).scalar() or "-"
                        st.write(f"{log.change_date}：{old_name} → {new_name}（{log.reason or '无原因'}）")
                else:
                    st.info("暂无变更记录")

        else:
            st.info("暂无供应商，请点击上方按钮添加")

    finally:
        db.close()
