# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 人员名单管理页面
对应设计文档 P11
"""

import streamlit as st
from db.database import SessionLocal
from dao.staff_dao import StaffDAO
from dao.user_dao import UserDAO


def render():
    """渲染人员名单管理页面"""
    st.header("⚙ 人员名单管理")

    db = SessionLocal()
    try:
        # Tab切换
        tab1, tab2, tab3, tab4 = st.tabs(["领用人", "经手人", "仓管员", "系统账号"])

        # === 领用人 ===
        with tab1:
            st.subheader("领用人名单")

            if st.button("➕ 添加领用人", key="add_receiver"):
                st.session_state.show_receiver_dialog = True

            if st.session_state.get("show_receiver_dialog", False):
                with st.expander("添加领用人", expanded=True):
                    new_name = st.text_input("姓名", key="new_receiver_name")
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("保存", key="save_receiver"):
                            if new_name:
                                StaffDAO.create(db, name=new_name, role="receiver")
                                st.success(f"已添加：{new_name}")
                                st.session_state.show_receiver_dialog = False
                                st.rerun()
                            else:
                                st.error("请输入姓名")
                    with col2:
                        if st.button("取消", key="cancel_receiver"):
                            st.session_state.show_receiver_dialog = False
                            st.rerun()

            receivers = StaffDAO.get_receivers(db)
            if receivers:
                for r in receivers:
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.write(f"• {r.name}")
                    with col2:
                        if st.button("删除", key=f"del_receiver_{r.id}"):
                            StaffDAO.delete(db, r.id)
                            st.rerun()
            else:
                st.info("暂无领用人")

        # === 经手人 ===
        with tab2:
            st.subheader("经手人名单")

            if st.button("➕ 添加经手人", key="add_agent"):
                st.session_state.show_agent_dialog = True

            if st.session_state.get("show_agent_dialog", False):
                with st.expander("添加经手人", expanded=True):
                    new_name = st.text_input("姓名", key="new_agent_name")
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("保存", key="save_agent"):
                            if new_name:
                                StaffDAO.create(db, name=new_name, role="agent")
                                st.success(f"已添加：{new_name}")
                                st.session_state.show_agent_dialog = False
                                st.rerun()
                            else:
                                st.error("请输入姓名")
                    with col2:
                        if st.button("取消", key="cancel_agent"):
                            st.session_state.show_agent_dialog = False
                            st.rerun()

            agents = StaffDAO.get_agents(db)
            if agents:
                for a in agents:
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.write(f"• {a.name}")
                    with col2:
                        if st.button("删除", key=f"del_agent_{a.id}"):
                            StaffDAO.delete(db, a.id)
                            st.rerun()
            else:
                st.info("暂无经手人")

        # === 仓管员 ===
        with tab3:
            st.subheader("仓管员名单")

            if st.button("➕ 添加仓管员", key="add_keeper"):
                st.session_state.show_keeper_dialog = True

            if st.session_state.get("show_keeper_dialog", False):
                with st.expander("添加仓管员", expanded=True):
                    new_name = st.text_input("姓名", key="new_keeper_name")
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("保存", key="save_keeper"):
                            if new_name:
                                StaffDAO.create(db, name=new_name, role="keeper")
                                st.success(f"已添加：{new_name}")
                                st.session_state.show_keeper_dialog = False
                                st.rerun()
                            else:
                                st.error("请输入姓名")
                    with col2:
                        if st.button("取消", key="cancel_keeper"):
                            st.session_state.show_keeper_dialog = False
                            st.rerun()

            keepers = StaffDAO.get_keepers(db)
            if keepers:
                for k in keepers:
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.write(f"• {k.name}")
                    with col2:
                        if st.button("删除", key=f"del_keeper_{k.id}"):
                            StaffDAO.delete(db, k.id)
                            st.rerun()
            else:
                st.info("暂无仓管员")

        # === 系统账号 ===
        with tab4:
            st.subheader("系统账号")

            if st.button("➕ 添加账号", key="add_user"):
                st.session_state.show_user_dialog = True

            if st.session_state.get("show_user_dialog", False):
                with st.expander("添加账号", expanded=True):
                    new_account = st.text_input("账号", key="new_user_account")
                    new_password = st.text_input("密码", type="password", key="new_user_password")
                    new_role = st.selectbox("角色", ["keeper", "admin", "viewer"], key="new_user_role")

                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("保存", key="save_user"):
                            if new_account and new_password:
                                UserDAO.create(db, account=new_account, password=new_password, role=new_role)
                                st.success(f"已添加账号：{new_account}")
                                st.session_state.show_user_dialog = False
                                st.rerun()
                            else:
                                st.error("请输入账号和密码")
                    with col2:
                        if st.button("取消", key="cancel_user"):
                            st.session_state.show_user_dialog = False
                            st.rerun()

            users = UserDAO.get_all(db)
            if users:
                user_data = []
                for u in users:
                    user_data.append({
                        "账号": u.account,
                        "角色": u.role,
                        "状态": "✅ 启用" if u.is_active else "❌ 禁用"
                    })
                st.dataframe(user_data, width='stretch', hide_index=True)
            else:
                st.info("暂无账号")

    finally:
        db.close()
