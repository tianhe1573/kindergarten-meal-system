# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 出库录入页面
对应设计文档 P05
"""

import streamlit as st
import pandas as pd
import hashlib
from datetime import date
from decimal import Decimal
from db.database import SessionLocal
from dao.outbound_dao import OutboundDAO
from dao.inbound_dao import InboundDAO
from dao.food_dao import FoodDAO
from dao.category_dao import CategoryDAO
from dao.staff_dao import StaffDAO
from dao.imported_file_dao import ImportedFileDAO
from sqlalchemy.exc import IntegrityError
from utils.doc_no_generator import DocNoGenerator


def _friendly_error(e: Exception, context: str = "操作") -> str:
    """将异常转换为自然语言提示"""
    err = str(e).lower()
    if "unique constraint" in err or "duplicate" in err or "已存在" in err:
        return f"❌ {context}失败：记录已存在，可能是重复提交，请刷新页面后重试。"
    if "integrity" in err:
        return f"❌ {context}失败：数据重复或格式有问题，请检查输入内容。"
    if "locked" in err or "database is locked" in err:
        return f"❌ {context}失败：数据库被占用（可能是其他程序正在写入），请稍后重试。"
    if "null" in err and ("not null" in err or "notnull" in err):
        return f"❌ {context}失败：缺少必填字段，请检查表单是否填写完整。"
    if "foreign key" in err or "外键" in err:
        return f"❌ {context}失败：关联数据不存在（如供应商、分类等），请先在对应模块中添加。"
    # 通用兜底
    return f"❌ {context}失败：系统处理时发生异常，请检查输入内容或联系管理员。"


def render():
    """渲染出库录入页面"""
    st.header("📤 出库录入")

    canteen_id = st.session_state.get("canteen_id", 1)
    today = date.today()

    db = SessionLocal()
    try:
        # Tab切换
        tab1, tab2, tab3 = st.tabs(["手动录入", "Excel导入", "一键出库"])

        # === 手动录入 ===
        with tab1:
            max_seq = OutboundDAO.get_max_seq(db, today, canteen_id)
            doc_no = DocNoGenerator.generate_no("CK", max_seq + 1, today)

            col_left, col_right = st.columns([1, 1])
            with col_left:
                outbound_date = st.date_input("出库日期", value=today, key="outbound_date", format="YYYY/MM/DD")
            with col_right:
                st.text_input("单据号", value=doc_no, disabled=True, key="outbound_doc_no")

            st.subheader("食材明细")

            # 获取领用人名单
            receivers = StaffDAO.get_receivers(db)
            receiver_options = [r.name for r in receivers]

            # 初始化明细
            if "outbound_items" not in st.session_state:
                st.session_state.outbound_items = [
                    {"食材名称": "", "单位": "", "数量": 0.0, "单价": 0.0, "金额": 0.0, "领用人": ""}
                ]

            col_a, col_b = st.columns([1, 5])
            with col_a:
                if st.button("➕ 添加行", key="add_outbound_row"):
                    st.session_state.outbound_items.append(
                        {"食材名称": "", "单位": "", "数量": 0.0, "单价": 0.0, "金额": 0.0, "领用人": ""}
                    )

            edited_df = st.data_editor(
                st.session_state.outbound_items,
                num_rows="dynamic",
                width='stretch',
                column_config={
                    "食材名称": st.column_config.TextColumn("食材名称", required=True),
                    "单位": st.column_config.TextColumn("单位", required=True),
                    "数量": st.column_config.NumberColumn("数量", min_value=0, format="%.3f", required=True),
                    "单价": st.column_config.NumberColumn("单价", format="%.2f"),
                    "金额": st.column_config.NumberColumn("金额", format="%.2f", disabled=True),
                    "领用人": st.column_config.SelectboxColumn("领用人", options=receiver_options if receiver_options else ["无"]),
                },
                hide_index=True,
                key="outbound_editor"
            )

            # 计算金额
            total_amount = Decimal('0')
            for item in edited_df:
                if item.get("数量") and item.get("单价"):
                    amt = Decimal(str(item["数量"])) * Decimal(str(item["单价"]))
                    total_amount += amt

            st.write(f"**合计金额：¥{total_amount:.2f}**")

            # 保存按钮
            if st.button("保存出库单", type="primary", width='stretch'):
                errors = []
                if not edited_df:
                    errors.append("请添加至少一条食材明细")
                for idx, item in enumerate(edited_df):
                    if not item.get("食材名称"):  # 食材名称为空
                        errors.append(f"第{idx+1}行：食材名称不能为空")
                    if not item.get("数量") or item.get("数量") <= 0:
                        errors.append(f"第{idx+1}行：数量必须大于0")
                    if not item.get("单价") or item.get("单价") <= 0:
                        errors.append(f"第{idx+1}行：单价必须大于0")

                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    try:
                        main = OutboundDAO.create_main(
                            db,
                            doc_no=doc_no,
                            outbound_date=outbound_date,
                            canteen_id=canteen_id,
                            source="manual",
                            created_by=st.session_state.user.get("account", "unknown")
                        )

                        for idx, item in enumerate(edited_df):
                            amount = Decimal(str(item.get("数量", 0))) * Decimal(str(item.get("单价", 0)))
                            OutboundDAO.create_detail(
                                db,
                                main_id=main.id,
                                food_name=item.get("食材名称", ""),
                                unit=item.get("单位", "斤"),
                                quantity=Decimal(str(item.get("数量", 0))),
                                unit_price=Decimal(str(item.get("单价", 0))),
                                amount=amount,
                                receiver=item.get("领用人"),
                                seq_no=idx + 1
                            )

                        db.commit()
                        st.success(f"出库单保存成功！单据号：{doc_no}")
                        st.session_state.outbound_items = [
                            {"食材名称": "", "单位": "", "数量": 0.0, "单价": 0.0, "金额": 0.0, "领用人": ""}
                        ]
                        st.rerun()

                    except Exception as e:
                        db.rollback()
                        st.error(_friendly_error(e, "出库单保存"))

        # === Excel导入 ===
        with tab2:
            st.info("请上传 .xlsx 格式的出库单文件（必需列：食材名称、数量）")
            
            uploaded_file = st.file_uploader("选择文件", type=["xlsx"], key="outbound_excel_upload")
            
            # 默认领用人选择
            receivers = StaffDAO.get_receivers(db)
            receiver_options = [r.name for r in receivers]
            default_receiver = st.selectbox(
                "默认领用人（Excel中未指定时使用）",
                options=receiver_options if receiver_options else ["无"],
                key="excel_default_receiver"
            )
            
            if uploaded_file is not None:
                file_bytes = uploaded_file.getvalue()
                file_hash = hashlib.sha256(file_bytes).hexdigest()
                original_filename = uploaded_file.name
                
                # 缓存文件信息到 session_state，供确认导入时使用
                st.session_state.outbound_file_hash = file_hash
                st.session_state.outbound_file_name = original_filename
                
                # 解析前：检查是否已导入（提示但不阻止解析）
                existing_record = ImportedFileDAO.get_by_hash(db, file_hash)
                already_imported = existing_record is not None
                
                if already_imported:
                    st.warning(
                        f"⚠️ 该文件已于 {existing_record.import_date} 导入过（"
                        f"{existing_record.record_count} 条记录，上次导入人：{existing_record.imported_by or '未知'}）。"
                        f"导入后将创建重复数据，请确认后再操作。"
                    )
                
                if st.button("解析并预览", type="primary", key="parse_outbound_excel"):
                    from utils.excel_importer import OutboundExcelImporter
                    
                    with st.spinner("正在解析..."):
                        success_list, error_list = OutboundExcelImporter.parse(
                            file_bytes,
                            default_receiver if default_receiver != "无" else None
                        )
                    
                    st.session_state.outbound_excel_data = success_list
                    st.session_state.outbound_excel_errors = error_list
                    st.session_state.outbound_already_imported = already_imported
                
                # 显示错误
                if st.session_state.get("outbound_excel_errors"):
                    for err in st.session_state.outbound_excel_errors:
                        st.warning(f"⚠️ {err}")
                
                # 显示预览数据
                if st.session_state.get("outbound_excel_data"):
                    data = st.session_state.outbound_excel_data
                    st.write(f"**共解析 {len(data)} 条出库记录**")
                    
                    df_preview = pd.DataFrame(data)
                    st.dataframe(
                        df_preview[["food_name", "unit", "quantity", "unit_price", "receiver"]],
                        width='stretch',
                        column_config={
                            "food_name": "食材名称",
                            "unit": "单位",
                            "quantity": st.column_config.NumberColumn("数量", format="%.3f"),
                            "unit_price": st.column_config.NumberColumn("单价", format="%.2f"),
                            "receiver": "领用人",
                        },
                        hide_index=True
                    )
                    
                    # 计算总金额
                    total = sum(float(d["quantity"]) * float(d["unit_price"]) for d in data if d["unit_price"])
                    st.metric("预估总金额", f"¥{total:,.2f}")
                    
                    # === 判断是否已导入 ===
                    already = st.session_state.get("outbound_already_imported", False)
                    if already:
                        st.error("❌ 该文件已经导入过，不能重复导入。请更换文件后重新操作。")
                    else:
                        outbound_date = st.date_input("出库日期", value=today, key="excel_outbound_date", format="YYYY/MM/DD")
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("确认导入", type="primary", key="confirm_outbound_import"):
                                try:
                                    # 生成单据号
                                    max_seq = OutboundDAO.get_max_seq(db, outbound_date, canteen_id)
                                    doc_no = DocNoGenerator.generate_no("CK", max_seq + 1, outbound_date)
                                    
                                    # 创建主表
                                    main = OutboundDAO.create_main(
                                        db,
                                        doc_no=doc_no,
                                        outbound_date=outbound_date,
                                        canteen_id=canteen_id,
                                        source="excel",
                                        created_by=st.session_state.user.get("account", "unknown")
                                    )
                                    
                                    # 创建明细
                                    for idx, item in enumerate(data):
                                        amount = item["quantity"] * item["unit_price"] if item["unit_price"] else Decimal('0')
                                        OutboundDAO.create_detail(
                                            db,
                                            main_id=main.id,
                                            food_name=item["food_name"],
                                            unit=item["unit"],
                                            quantity=item["quantity"],
                                            unit_price=item["unit_price"],
                                            amount=amount,
                                            receiver=item["receiver"],
                                            seq_no=idx + 1
                                        )
                                    
                                    db.commit()
                                    
                                    # 记录导入文件
                                    ImportedFileDAO.create(
                                        db,
                                        file_hash=file_hash,
                                        original_filename=original_filename,
                                        canteen_id=canteen_id,
                                        import_date=today,
                                        imported_by=st.session_state.user.get("account", "unknown"),
                                        record_count=len(data)
                                    )
                                    db.commit()
                                    
                                    st.success(f"✅ 导入成功！单据号：{doc_no}，共 {len(data)} 条")
                                    st.session_state.outbound_excel_data = None
                                    st.session_state.outbound_excel_errors = None
                                    st.session_state.outbound_file_hash = None
                                    st.session_state.outbound_already_imported = None
                                    
                                except IntegrityError as e:
                                    db.rollback()
                                    st.error(_friendly_error(e, "导入"))
                                except Exception as e:
                                    db.rollback()
                                    st.error(_friendly_error(e, "导入"))
                        
                        with col2:
                            if st.button("取消", key="cancel_outbound_import"):
                                st.session_state.outbound_excel_data = None
                                st.session_state.outbound_excel_errors = None
                                st.rerun()

        # === 一键出库 ===
        with tab3:
            st.subheader("一键出库")

            col_left, col_right = st.columns([1, 1])
            with col_left:
                select_date = st.date_input("选择入库日期", value=today, key="quick_outbound_date", format="YYYY/MM/DD")
            with col_right:
                receiver = st.selectbox("领用人", options=receiver_options if receiver_options else ["无"], key="quick_outbound_receiver")

            if st.button("查询该日入库", width='stretch'):
                # 获取当日入库食材
                inbound_mains = InboundDAO.get_by_date(db, select_date, canteen_id)
                if inbound_mains:
                    all_details = []
                    for main in inbound_mains:
                        for detail in main.details:
                            # 粮油类(S05)和调味品类(S06)默认不勾选
                            default_check = detail.category_id not in ["S05", "S06"]
                            has_price = InboundDAO.get_latest_price(db, detail.food_name, canteen_id)
                            all_details.append({
                                "勾选": default_check,
                                "类别": detail.category_id,
                                "食材名称": detail.food_name,
                                "单位": detail.unit,
                                "数量": float(detail.quantity),
                                "单价": float(has_price) if has_price else 0.0,
                                "出库数量": float(detail.quantity)
                            })
                    st.session_state.quick_outbound_items = all_details
                else:
                    st.warning("该日期无入库记录")

            # 显示食材列表
            if "quick_outbound_items" in st.session_state and st.session_state.quick_outbound_items:
                st.write("**该日入库食材清单：**")
                st.caption("粮油类、调味品类默认不勾选，其他默认全选")

                edited_quick = st.data_editor(
                    st.session_state.quick_outbound_items,
                    width='stretch',
                    column_config={
                        "勾选": st.column_config.CheckboxColumn("勾选", default=True),
                        "类别": st.column_config.TextColumn("类别", disabled=True),
                        "食材名称": st.column_config.TextColumn("食材名称", disabled=True),
                        "单位": st.column_config.TextColumn("单位", disabled=True),
                        "数量": st.column_config.NumberColumn("入库数量", disabled=True),
                        "单价": st.column_config.NumberColumn("单价", disabled=True),
                        "出库数量": st.column_config.NumberColumn("出库数量", min_value=0, format="%.3f"),
                    },
                    hide_index=True,
                    key="quick_outbound_editor"
                )

                # 计算勾选的总金额
                total_selected = Decimal('0')
                for item in edited_quick:
                    if item.get("勾选") and item.get("出库数量", 0) > 0:
                        total_selected += Decimal(str(item.get("出库数量", 0))) * Decimal(str(item.get("单价", 0)))

                st.write(f"**勾选出库总金额：¥{total_selected:.2f}**")

                if st.button("确认一键出库", type="primary", width='stretch'):
                    try:
                        max_seq = OutboundDAO.get_max_seq(db, select_date, canteen_id)
                        doc_no = DocNoGenerator.generate_no("CK", max_seq + 1, select_date)

                        main = OutboundDAO.create_main(
                            db,
                            doc_no=doc_no,
                            outbound_date=select_date,
                            canteen_id=canteen_id,
                            source="one_click",
                            created_by=st.session_state.user.get("account", "unknown")
                        )

                        count = 0
                        for idx, item in enumerate(edited_quick):
                            if item.get("勾选") and item.get("出库数量", 0) > 0:
                                qty = Decimal(str(item.get("出库数量", 0)))
                                price = Decimal(str(item.get("单价", 0)))
                                amount = qty * price
                                OutboundDAO.create_detail(
                                    db,
                                    main_id=main.id,
                                    food_name=item.get("食材名称", ""),
                                    unit=item.get("单位", "斤"),
                                    quantity=qty,
                                    unit_price=price,
                                    amount=amount,
                                    receiver=receiver,
                                    seq_no=idx + 1
                                )
                                count += 1

                        db.commit()
                        st.success(f"一键出库成功！单据号：{doc_no}，共出库 {count} 项")
                        del st.session_state.quick_outbound_items
                        st.rerun()

                    except Exception as e:
                        db.rollback()
                        st.error(_friendly_error(e, "一键出库"))

    finally:
        db.close()
