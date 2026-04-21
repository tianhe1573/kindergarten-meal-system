# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 入库录入页面
对应设计文档 P03
"""

import streamlit as st
import pandas as pd
import hashlib
from datetime import date
from decimal import Decimal
from db.database import SessionLocal
from dao.inbound_dao import InboundDAO
from dao.supplier_dao import SupplierDAO
from dao.food_dao import FoodDAO
from dao.imported_file_dao import ImportedFileDAO
from sqlalchemy.exc import IntegrityError
from dao.category_dao import CategoryDAO
from dao.staff_dao import StaffDAO
from db.models import Food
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
    """渲染入库录入页面"""
    st.header("📥 入库录入")

    canteen_id = st.session_state.get("canteen_id", 1)
    today = date.today()

    db = SessionLocal()
    try:
        # Tab切换
        tab1, tab2 = st.tabs(["手动录入", "Excel导入"])

        # === 手动录入 ===
        with tab1:
            # 获取下一个单据号
            max_seq = InboundDAO.get_max_seq(db, today, canteen_id)
            doc_no = DocNoGenerator.generate_no("RK", max_seq + 1, today)

            col_left, col_right = st.columns([1, 1])
            with col_left:
                inbound_date = st.date_input("入库日期", value=today, key="inbound_date", format="YYYY/MM/DD")
            with col_right:
                st.text_input("单据号", value=doc_no, disabled=True, key="inbound_doc_no")

            # 供应商选择
            suppliers = SupplierDAO.get_active(db)
            supplier_options = {s.name: s.id for s in suppliers}
            supplier_name = st.selectbox("供应商", options=list(supplier_options.keys()) if supplier_options else ["无"], key="inbound_supplier")

            # 获取食材类别
            categories = CategoryDAO.get_all(db)
            category_options = {c.name: c.id for c in categories}

            # 获取经手人/仓管员名单
            agents = StaffDAO.get_agents(db)
            keepers = StaffDAO.get_keepers(db)
            agent_options = [a.name for a in agents]
            keeper_options = [k.name for k in keepers]

            st.subheader("食材明细")

            # 使用 data_editor 初始化
            if "inbound_items" not in st.session_state:
                st.session_state.inbound_items = [
                    {"类别": "", "食材名称": "", "规格": "", "单位": "", "数量": 0.0, "单价": 0.0, "金额": 0.0, "存放位置": ""}
                ]

            # 按钮：添加行
            col_a, col_b = st.columns([1, 5])
            with col_a:
                if st.button("➕ 添加行", key="add_inbound_row"):
                    st.session_state.inbound_items.append(
                        {"类别": "", "食材名称": "", "规格": "", "单位": "", "数量": 0.0, "单价": 0.0, "金额": 0.0, "存放位置": ""}
                    )

            # 明细表格
            edited_df = st.data_editor(
                st.session_state.inbound_items,
                num_rows="dynamic",
                width='stretch',
                column_config={
                    "类别": st.column_config.SelectboxColumn(
                        "类别",
                        options=list(category_options.keys()),
                        required=True
                    ),
                    "食材名称": st.column_config.TextColumn("食材名称", required=True),
                    "规格": st.column_config.TextColumn("规格"),
                    "单位": st.column_config.TextColumn("单位", required=True),
                    "数量": st.column_config.NumberColumn("数量", min_value=0, format="%.3f", required=True),
                    "单价": st.column_config.NumberColumn("单价", min_value=0, format="%.2f", required=True),
                    "金额": st.column_config.NumberColumn("金额", format="%.2f", disabled=True),
                    "存放位置": st.column_config.TextColumn("存放位置"),
                },
                hide_index=True,
                key="inbound_editor"
            )

            # 计算金额
            total_amount = Decimal('0')
            for item in edited_df:
                if item.get("数量") and item.get("单价"):
                    amt = Decimal(str(item["数量"])) * Decimal(str(item["单价"]))
                    total_amount += amt

            st.write(f"**合计金额：¥{total_amount:.2f}**")

            st.divider()

            # 其他信息
            col_left2, col_right2 = st.columns([1, 1])
            with col_left2:
                expiry_date = st.date_input("保质期至（选填）", value=None, key="inbound_expiry", format="YYYY/MM/DD")
                handler = st.selectbox("经手人", options=agent_options if agent_options else ["无"], key="inbound_handler")
            with col_right2:
                storage_location = st.text_input("存放位置", key="inbound_storage_location")
                keeper = st.selectbox("仓管员", options=keeper_options if keeper_options else ["无"], key="inbound_keeper")

            remark = st.text_area("备注", key="inbound_remark")

            # 保存按钮
            if st.button("保存入库单", type="primary", width='stretch'):
                # 前端校验
                errors = []
                if not supplier_name or supplier_name == "无":
                    errors.append("请选择供应商")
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
                    # 保存数据库
                    try:
                        # 创建主表
                        supplier_id = supplier_options.get(supplier_name)
                        main = InboundDAO.create_main(
                            db,
                            doc_no=doc_no,
                            inbound_date=inbound_date,
                            canteen_id=canteen_id,
                            supplier_id=supplier_id,
                            handler=handler,
                            keeper=keeper,
                            remark=remark,
                            source="manual",
                            created_by=st.session_state.user.get("account", "unknown")
                        )

                        # 创建明细
                        for idx, item in enumerate(edited_df):
                            category_id = category_options.get(item.get("类别", ""), "")
                            qty = Decimal(str(item.get("数量", 0)))
                            price = Decimal(str(item.get("单价", 0)))
                            amount = qty * price
                            InboundDAO.create_detail(
                                db,
                                main_id=main.id,
                                category_id=category_id,
                                food_name=item.get("食材名称", ""),
                                unit=item.get("单位", "斤"),
                                quantity=qty,
                                unit_price=price,
                                amount=amount,
                                spec=item.get("规格"),
                                expiry_date=expiry_date,
                                storage_location=item.get("存放位置"),
                                seq_no=idx + 1
                            )

                        # 更新总金额
                        InboundDAO.update_total_amount(db, main.id)
                        db.commit()

                        st.success(f"入库单保存成功！单据号：{doc_no}")
                        # 清空表单
                        st.session_state.inbound_items = [
                            {"类别": "", "食材名称": "", "规格": "", "单位": "", "数量": 0.0, "单价": 0.0, "金额": 0.0, "存放位置": ""}
                        ]
                        st.rerun()

                    except IntegrityError as e:
                        db.rollback()
                        err_str = str(e).lower()
                        if "unique constraint" in err_str:
                            st.error("❌ 数据保存失败：记录已存在，请勿重复添加。")
                        else:
                            st.error("❌ 数据保存失败，可能是数据重复或格式问题。")
                    except Exception as e:
                        db.rollback()
                        st.error(_friendly_error(e, "入库单保存"))

        # === Excel导入 ===
        with tab2:
            st.info("请上传 .xlsx 格式的入库单文件（格式同旧台账：每sheet一天）")
            
            uploaded_file = st.file_uploader("选择文件", type=["xlsx"], key="inbound_excel_upload")
            
            # 默认供应商选择
            suppliers = SupplierDAO.get_active(db)
            supplier_options = {s.name: s.id for s in suppliers}
            default_supplier = st.selectbox(
                "默认供应商（Excel中未识别时使用）",
                options=list(supplier_options.keys()) if supplier_options else ["无"],
                key="excel_default_supplier"
            )
            
            if uploaded_file is not None:
                file_bytes = uploaded_file.getvalue()
                file_hash = hashlib.sha256(file_bytes).hexdigest()
                original_filename = uploaded_file.name
                
                # 缓存文件信息到 session_state，供确认导入时使用
                st.session_state.inbound_file_hash = file_hash
                st.session_state.inbound_file_name = original_filename
                
                # 解析前：检查是否已导入（提示但不阻止解析）
                existing_record = ImportedFileDAO.get_by_hash(db, file_hash)
                already_imported = existing_record is not None
                
                if already_imported:
                    st.warning(
                        f"⚠️ 该文件已于 {existing_record.import_date} 导入过（"
                        f"{existing_record.record_count} 条记录，上次导入人：{existing_record.imported_by or '未知'}）。"
                        f"导入后将创建重复数据，请确认后再操作。"
                    )
                
                if st.button("解析并预览", type="primary", key="parse_inbound_excel"):
                    from utils.excel_importer import InboundExcelImporter

                    # 构建已有分类映射 {分类名: 分类ID}
                    categories = CategoryDAO.get_all(db)
                    category_name_to_id = {c.name: c.id for c in categories}

                    with st.spinner("正在解析..."):
                        success_list, error_list, new_categories = InboundExcelImporter.parse_old_ledger(
                            file_bytes,
                            default_supplier if default_supplier != "无" else None,
                            existing_categories=category_name_to_id,
                        )

                    st.session_state.inbound_excel_data = success_list
                    st.session_state.inbound_excel_errors = error_list
                    st.session_state.inbound_new_categories = list(new_categories)
                    st.session_state.inbound_already_imported = already_imported

                # 显示新发现的分类
                new_cats = st.session_state.get("inbound_new_categories", [])
                if new_cats:
                    st.info(
                        f"检测到 **{len(new_cats)} 个新分类**（Excel中有但系统中不存在）："
                        f" `{', '.join(new_cats)}`。导入时将自动添加到分类库。")

                # 显示解析错误
                if st.session_state.get("inbound_excel_errors"):
                    for err in st.session_state.inbound_excel_errors[:5]:
                        st.warning(f"⚠️ {err}")
                
                # 显示预览数据
                if st.session_state.get("inbound_excel_data"):
                    data = st.session_state.inbound_excel_data
                    st.write(f"**共解析 {len(data)} 条入库记录**")
                    
                    # 按日期分组统计
                    df_preview = pd.DataFrame(data)
                    st.dataframe(
                        df_preview[["inbound_date", "supplier", "category", "food_name", "unit", "quantity", "unit_price", "amount"]],
                        width='stretch',
                        column_config={
                            "inbound_date": "入库日期",
                            "supplier": "供应商",
                            "category": "分类",
                            "food_name": "食材名称",
                            "unit": "单位",
                            "quantity": st.column_config.NumberColumn("数量", format="%.3f"),
                            "unit_price": st.column_config.NumberColumn("单价", format="%.2f"),
                            "amount": st.column_config.NumberColumn("金额", format="%.2f"),
                        },
                        hide_index=True
                    )
                    
                    # 总金额
                    total = sum(float(d["amount"]) for d in data)
                    st.metric("总金额", f"¥{total:,.2f}")
                    
                    # === 判断是否已导入 ===
                    already = st.session_state.get("inbound_already_imported", False)
                    if already:
                        st.error("❌ 该文件已经导入过，不能重复导入。请更换文件后重新操作。")
                    else:
                        from utils.excel_importer import InboundExcelImporter

                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("确认导入", type="primary", key="confirm_inbound_import"):
                                try:
                                    # ---- 1. 处理新分类：添加到 category 表 ----
                                    new_cats = st.session_state.get("inbound_new_categories", [])
                                    category_map = {c.name: c.id for c in categories}
                                    category_map.update({c.id: c.id for c in categories})  # ID也支持

                                    if new_cats:
                                        from db.models import Category
                                        # 收集本次循环已占用的所有ID（在 session 中，尚未 commit）
                                        used_ids_this_batch = set()
                                        # 从数据库已存在的ID也要排除
                                        existing_ids = {c.id for c in categories}

                                        for cat_name in new_cats:
                                            # 找出一个未占用的ID
                                            guessed = InboundExcelImporter.guess_category_id(cat_name)
                                            if guessed not in existing_ids and guessed not in used_ids_this_batch:
                                                cat_id = guessed
                                            else:
                                                # ID被占用，从C01开始找下一个可用ID
                                                n = 1
                                                while f"C{n:02d}" in existing_ids or f"C{n:02d}" in used_ids_this_batch:
                                                    n += 1
                                                cat_id = f"C{n:02d}"
                                            used_ids_this_batch.add(cat_id)

                                            new_cat = Category(
                                                id=cat_id,
                                                name=cat_name,
                                                alert_threshold=0,
                                                unit_examples=""
                                            )
                                            db.add(new_cat)
                                            category_map[cat_name] = cat_id
                                        db.commit()
                                        # 刷新分类映射
                                        categories = CategoryDAO.get_all(db)
                                        category_map = {c.name: c.id for c in categories}
                                        category_map.update({c.id: c.id for c in categories})

                                    # ---- 2. 添加新食材到 food 表 ----
                                    new_foods = set()
                                    for item in data:
                                        fname = item.get("food_name_original", item["food_name"]).strip()
                                        cat_name = item.get("category", "")
                                        cat_id = category_map.get(cat_name, "")
                                        unit = item.get("unit", "斤")
                                        new_foods.add((fname, cat_id, unit))

                                    for fname, cat_id, unit in new_foods:
                                        if fname:
                                            exists = db.query(Food).filter(Food.name == fname).first()
                                            if not exists:
                                                try:
                                                    FoodDAO.create(
                                                        db,
                                                        name=fname,
                                                        category_id=cat_id if cat_id else None,
                                                        unit=unit
                                                    )
                                                except Exception:
                                                    db.rollback()

                                    # ---- 3. 添加新供应商到 supplier 表 ----
                                    new_suppliers = set()
                                    for item in data:
                                        supplier_name = item.get("supplier", "").strip()
                                        if supplier_name and supplier_name not in supplier_options:
                                            new_suppliers.add(supplier_name)

                                    # 创建新供应商
                                    supplier_id_map = dict(supplier_options)  # 复制已有映射
                                    for supplier_name in new_suppliers:
                                        if supplier_name:
                                            try:
                                                supplier = SupplierDAO.create(db, name=supplier_name)
                                                supplier_id_map[supplier_name] = supplier.id
                                            except Exception:
                                                pass  # 供应商可能已存在

                                    # ---- 4. 按日期+供应商分组创建入库单 ----
                                    from collections import defaultdict

                                    groups = defaultdict(list)
                                    for item in data:
                                        key = (item["inbound_date"], item["supplier"])
                                        groups[key].append(item)

                                    imported_count = 0
                                    for (inbound_date, supplier_name), items in groups.items():
                                        max_seq = InboundDAO.get_max_seq(db, inbound_date, canteen_id)
                                        doc_no = DocNoGenerator.generate_no("RK", max_seq + 1, inbound_date)

                                        supplier_id = supplier_id_map.get(supplier_name)

                                        main = InboundDAO.create_main(
                                            db,
                                            doc_no=doc_no,
                                            inbound_date=inbound_date,
                                            canteen_id=canteen_id,
                                            supplier_id=supplier_id,
                                            source="excel",
                                            created_by=st.session_state.user.get("account", "unknown")
                                        )

                                        for idx, item in enumerate(items):
                                            category_id = category_map.get(item.get("category", ""), "")
                                            InboundDAO.create_detail(
                                                db,
                                                main_id=main.id,
                                                category_id=category_id,
                                                food_name=item["food_name"],
                                                unit=item["unit"],
                                                quantity=item["quantity"],
                                                unit_price=item["unit_price"],
                                                amount=item["amount"],
                                                seq_no=idx + 1
                                            )

                                        InboundDAO.update_total_amount(db, main.id)
                                        imported_count += len(items)

                                    db.commit()

                                    # ---- 4. 记录导入文件 ----
                                    ImportedFileDAO.create(
                                        db,
                                        file_hash=file_hash,
                                        original_filename=original_filename,
                                        canteen_id=canteen_id,
                                        import_date=today,
                                        imported_by=st.session_state.user.get("account", "unknown"),
                                        record_count=imported_count
                                    )
                                    db.commit()

                                    st.success(
                                        f"导入成功！共 {imported_count} 条入库记录，"
                                        f"{len(new_cats)} 个新分类，{len(new_foods)} 个新食材。"
                                    )
                                    st.session_state.inbound_excel_data = None
                                    st.session_state.inbound_excel_errors = None
                                    st.session_state.inbound_new_categories = None
                                    st.session_state.inbound_file_hash = None
                                    st.session_state.inbound_already_imported = None

                                except IntegrityError as e:
                                    db.rollback()
                                    err_str = str(e).lower()
                                    if "file_hash" in err_str or "unique constraint" in err_str:
                                        st.error("文件已导入过，请勿重复导入。")
                                    else:
                                        st.error(f"数据保存失败，请检查后重试。错误: {str(e)}")
                                except Exception as e:
                                    db.rollback()
                                    st.error(_friendly_error(e, "导入"))
                        
                        with col2:
                            if st.button("取消", key="cancel_inbound_import"):
                                st.session_state.inbound_excel_data = None
                                st.session_state.inbound_excel_errors = None
                                st.session_state.inbound_new_categories = None
                                st.rerun()

    finally:
        db.close()
