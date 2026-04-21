# -*- coding: utf-8 -*-
"""
小苹果幼儿园食堂管理系统 - 主入口
功能：登录页面 + 食堂切换 + 侧边栏导航
"""

import streamlit as st
from datetime import datetime
import sys
import os

# 添加项目的根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import SessionLocal, init_database
from service.auth_service import AuthService
from service.canteen_service import CanteenService
from service.alert_service import AlertService

# 页面配置
st.set_page_config(
    page_title="小苹果 - 幼儿园食堂管理系统",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 初始化数据库（仅首次运行）
def init_db():
    init_database()

init_db()

# 汉化日期控件（翻译日历弹出框中的英文）
st.html("""<script>
(function(){
  document.documentElement.lang='zh-CN';
  var T={
    'January':'1月','February':'2月','March':'3月','April':'4月',
    'May':'5月','June':'6月','July':'7月','August':'8月',
    'September':'9月','October':'10月','November':'11月','December':'12月',
    'Jan':'1月','Feb':'2月','Mar':'3月','Apr':'4月',
    'Jun':'6月','Jul':'7月','Aug':'8月','Sep':'9月','Oct':'10月','Nov':'11月','Dec':'12月',
    'Su':'日','Mo':'一','Tu':'二','We':'三','Th':'四','Fr':'五','Sa':'六',
    'Sun':'日','Mon':'一','Tue':'二','Wed':'三','Thu':'四','Fri':'五','Sat':'六',
    'S':'日','M':'一','T':'二','W':'三','F':'五',
    'Today':'今天','Clear':'清除','Ok':'确定','Cancel':'取消','Apply':'应用',
    'to':'至','AM':'上午','PM':'下午','Choose date':'选择日期',
    'Previous':'上一月','Next':'下一月'
  };
  function tr(el){
    if(!el||!el.childNodes)return;
    for(var i=0;i<el.childNodes.length;i++){
      var c=el.childNodes[i];
      if(c.nodeType===3){
        var t=c.textContent.trim();
        if(T[t])c.textContent=T[t];
      }else if(c.nodeType===1){
        if(c.childNodes.length===1&&c.firstChild.nodeType===3){
          var t2=c.textContent.trim();
          if(T[t2])c.textContent=T[t2];
        }else{tr(c);}
      }
    }
  }
  function trAll(){tr(document.body);}
  trAll();
  new MutationObserver(function(muts){
    for(var m=0;m<muts.length;m++){
      for(var n=0;n<muts[m].addedNodes.length;n++){
        tr(muts[m].addedNodes[n]);
      }
    }
  }).observe(document.body,{childList:true,subtree:true});
})();
</script>""", unsafe_allow_javascript=True)

# 自定义CSS
st.markdown("""
<style>
        .login-title {
        text-align: center;
        font-size: 24px;
        font-weight: bold;
        margin: 60px 0 40px;
        color: #1F5C2E;
    }
    /* 登录页控件居中 */
    .login-form-wrapper {
        max-width: 300px;
        margin: 0 auto;
        text-align: center;
    }
    .alert-red {
        background-color: #ffebee;
        padding: 10px;
        border-radius: 5px;
        border-left: 4px solid #f44336;
        margin-bottom: 8px;
    }
    .alert-yellow {
        background-color: #fffde7;
        padding: 10px;
        border-radius: 5px;
        border-left: 4px solid #ffeb3b;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)


def login_page():
    """登录页面"""
    st.markdown('<div class="login-title">小苹果幼儿园食堂管理系统</div>', unsafe_allow_html=True)

    left, center, right = st.columns([2, 1, 2])
    with center:
        account = st.text_input("账号", placeholder="请输入账号", key="login_account")
        password = st.text_input("密码", type="password", placeholder="请输入密码", key="login_password")

        if st.button("登 录", use_container_width=True, type="primary"):
            if not account or not password:
                st.error("请输入账号和密码")
            else:
                db = SessionLocal()
                try:
                    result = AuthService.login(db, account, password)
                    if result["success"]:
                        st.session_state.logged_in = True
                        st.session_state.user = {
                            "id": result["user"].id,
                            "account": result["user"].account,
                            "role": result["user"].role
                        }
                        st.session_state.canteen_id = 1
                        st.session_state.canteen_name = "幼儿食堂"
                        st.session_state.current_page = "首页"
                        st.rerun()
                    else:
                        st.error(result["message"])
                finally:
                    db.close()

    st.caption("默认账号：admin / admin123")


def main_app():
    """主应用界面"""
    # 侧边栏
    with st.sidebar:
        st.title("🍎 小苹果")
        st.caption("食堂管理系统")

        # 食堂切换
        db = SessionLocal()
        try:
            canteens = CanteenService.get_all(db)
            canteen_options = {c.name: c.id for c in canteens}
            current_idx = 0 if st.session_state.canteen_id == 1 else 1
            current_canteen = st.selectbox(
                "当前食堂",
                options=list(canteen_options.keys()),
                index=current_idx,
                key="canteen_selector"
            )
            if current_canteen != st.session_state.canteen_name:
                st.session_state.canteen_id = canteen_options[current_canteen]
                st.session_state.canteen_name = current_canteen
        finally:
            db.close()

        st.divider()

        # 导航菜单
        st.subheader("⚙️ 功能导航")

        pages = {
            "首页": "📊 首页仪表盘",
            "入库录入": "📥 入库录入",
            "出库录入": "📤 出库录入",
            "出库历史": "🔍 出入库历史",
            "库存管理": "📦 库存管理",
            "预算管理": "💰 预算管理",
            "报表中心": "📋 报表中心",
        }

        management_pages = {
            "供应商管理": "🏭 供应商管理",
            "员工名单": "👥 员工名单",
            "食材分类": "🏷️ 食材分类",
        }

        for page_name, page_icon in pages.items():
            if st.button(page_icon, use_container_width=True, key=f"nav_{page_name}"):
                st.session_state.current_page = page_name

        st.divider()
        st.caption("🔧 管理")

        for page_name, page_icon in management_pages.items():
            if st.button(page_icon, use_container_width=True, key=f"nav_{page_name}"):
                st.session_state.current_page = page_name

        st.divider()

        # 退出登录
        if st.button("🚪 退出登录", use_container_width=True):
            st.session_state.clear()
            st.rerun()

    # 主内容区
    current_page = st.session_state.get("current_page", "首页")

    # 顶部预警信息栏
    db = SessionLocal()
    try:
        alerts = AlertService.check_all(db, st.session_state.canteen_id)
        alert_count = len(alerts["stock_low"]) + len(alerts["expiry"]) + len(alerts["budget"])
        if alert_count > 0:
            alert_text = []
            for item in alerts["stock_low"][:2]:
                alert_text.append(f"⚠️ {item['food_name']}库存不足")
            for item in alerts["expiry"][:1]:
                alert_text.append(f"⏰ {item['food_name']}临期")
            for item in alerts["budget"][:1]:
                alert_text.append(f"⚠️ 预算超支预警")
            st.warning(" | ".join(alert_text[:3]) + f"（共{alert_count}条预警）")
    finally:
        db.close()

    # 根据选择渲染页面
    if current_page == "首页":
        from views.dashboard import render as render_dashboard
        render_dashboard()
    elif current_page == "入库录入":
        from views.inbound_entry import render as render_inbound_entry
        render_inbound_entry()
    elif current_page == "出库录入":
        from views.outbound_entry import render as render_outbound_entry
        render_outbound_entry()
    elif current_page == "出库历史":
        from views.history_query import render as render_history_query
        render_history_query()
    elif current_page == "库存管理":
        from views.stock_summary import render as render_stock_summary
        render_stock_summary()
    elif current_page == "预算管理":
        from views.budget_manage import render as render_budget_manage
        render_budget_manage()
    elif current_page == "报表中心":
        from views.report_center import render as render_report_center
        render_report_center()
    elif current_page == "供应商管理":
        from views.supplier_manage import render as render_supplier_manage
        render_supplier_manage()
    elif current_page == "员工名单":
        from views.staff_manage import render as render_staff_manage
        render_staff_manage()
    elif current_page == "食材分类":
        from views.category_manage import render as render_category_manage
        render_category_manage()
    else:
        from views.dashboard import render as render_dashboard
        render_dashboard()


def main():
    """主函数"""
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        login_page()
    else:
        main_app()


if __name__ == "__main__":
    main()
