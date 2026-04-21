# 幼儿园食堂管理系统 (KMS)

基于 Python + Streamlit + SQLite 的幼儿园食堂管理系统。

## 功能特性

- **入库管理**：支持手动录入和Excel批量导入
- **出库管理**：日常食材领用记录
- **库存汇总**：实时库存查询与统计
- **预算管理**：月度预算编制与执行跟踪
- **数据报表**：收支报表、成本分析
- **供应商管理**：供应商档案管理
- **食材分类**：标准化食材分类体系

## 技术栈

- Python 3.12+
- Streamlit
- SQLAlchemy
- SQLite

## 快速开始

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 运行应用：
```bash
python main.py
```

3. 访问 http://localhost:8501

## 项目结构

```
KMS/
├── dao/              # 数据访问层
├── db/               # 数据库模型
├── service/          # 业务逻辑层
├── utils/            # 工具函数
├── views/            # Streamlit页面
├── pages/            # Streamlit多页面
├── main.py           # 应用入口
└── config.py         # 配置文件
```

## 许可证

MIT License
