# 企业合同档案管理系统

合同台账提供 Windows 个人版和网页版，可按合作方与分类整理合同、跟进到期续签，并把选定合同的清单与原件一起发给收件人。

**[下载 Windows 个人版 1.1.10（64 位安装包）](https://github.com/yuan199275144/contract-ledger/releases/download/v1.1.10/ContractLedger-Setup-1.1.10-x64.exe)** · [查看发布说明](https://github.com/yuan199275144/contract-ledger/releases/tag/v1.1.10)

安装或覆盖升级后，从桌面「合同台账」快捷方式打开。首次使用时选择数据目录，升级会沿用原来的合同和附件。

## 功能与截图

以下截图均使用演示数据。

### 合同工作台

工作台汇总合同份数和签约总金额。点选到期日历上的日期，可以查看当天到期的合同并打开详情。

![合同工作台汇总合同金额，并显示近期到期提醒和日历](docs/screenshots/01-dashboard.png)

### 合同档案与原件

新台账从「新增合同」开始。录入后可按分类浏览，悬停卡片预览，点击封面或左侧目录即可在右侧核对合作方、金额和期限。删除最后一份合同后，档案页恢复为空。

![合同档案的分类目录、卡片封面与所选合同摘要](docs/screenshots/02-contract-cards.png)

一份合同可以关联多份 Word 电子档和 PDF 扫描件，编辑时可以追加文件。在卡片摘要、表格或合同详情中均可导出原件。详情页按电子档和扫描件列出文件名，点对应的「导出」即可取回上传时的文件。

![在合同详情中按文件名选择要导出的电子档和扫描件](docs/screenshots/05-contract-originals.png)

### 到期预警与续签

预警页列出提醒期限内即将到期的生效合同，汇总涉及的签约金额。可按剩余天数筛选，打开合同详情，或直接点「续签」登记新的到期日期。

![到期预警显示涉及金额、到期分布以及可续签的合同明细](docs/screenshots/03-expiry-alerts.png)

### 导出清单与原件

在「合同档案」切换到「表格」，跨页勾选需要交付的合同。清单包含合同名称、原件文件名、金额、到期日期和备注。

- **用 Excel 打开**时，点「导出所选 Excel（含原件）」，一个工作簿内即可携带清单和 Word、PDF 原件。
- **用 WPS 或微信转发**时，可在「更多导出方式」选择「分享包 ZIP（台账和原件）」。收件人解压后可分别打开清单与原件。

![合同表格中勾选记录后可以导出所选合同](docs/screenshots/04-contract-export.png)

## 台账管理

| 功能 | 操作 |
| --- | --- |
| 分类与合作方 | 新增、编辑、删除或排序合同分类，管理合作企业、联系人、联系方式和行业。分类与合作方均可启用或禁用。 |
| 履约与流水 | 续签、提前终止和归档会更新合同状态。「流水台账」可按新增、修改、续签、终止、归档、删除六种操作筛选。在册合同可打开详情，删除后可用「查看该合同流水」追溯记录。 |
| 数据统计 | 按月份、分类、履约状态或合作方查看合同数量与签约金额，查看到期占比排行，导出分类统计 Excel。 |
| 网页版权限 | 超级管理员管理全部功能，档案管理员维护档案，普通员工查阅合同。 |
| 设置与备份 | 支持修改登录密码、配置系统参数和查看操作日志。从「系统设置 → 数据备份 → 导出备份 ZIP」可备份台账数据库、Word 电子档、PDF 扫描件和历史附件。 |

首次升级旧流水表前，系统会在所选数据目录的 `backup` 文件夹保存数据库快照。旧版删除记录若缺少合同编号和档案 ID，可在全部流水中按名称和时间查阅。

## 技术栈

### 前端
- Vue 3
- Element Plus
- Vue Router
- Pinia
- Axios
- Vite

### 后端
- Python 3.11
- FastAPI
- SQLite
- Pydantic
- python-jose (JWT)
- openpyxl (Excel导出)

## 项目结构

```
repo/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── routers/        # API路由
│   │   ├── models/         # 数据模型
│   │   ├── utils/          # 工具函数
│   │   └── database.py     # 数据库配置
│   ├── uploads/            # 上传文件目录
│   ├── main.py             # 应用入口
│   └── requirements.txt    # Python依赖
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── api/           # API接口
│   │   ├── components/    # 组件
│   │   ├── router/        # 路由配置
│   │   ├── stores/        # 状态管理
│   │   └── views/         # 页面
│   ├── public/            # 静态资源
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── db/                     # 数据库
    └── init_db.py         # 数据库初始化脚本
```

## 本地开发

### 后端启动

```bash
cd repo/backend
pip install -r requirements.txt
cd ../db
python init_db.py
cd ../backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 前端启动

```bash
cd repo/frontend
npm install
npm run dev
```

## Docker部署

### 构建镜像

```bash
docker build -t contract-management-system .
```

### 运行容器

```bash
docker run -d \
  --name contract-system \
  -p 8000:8000 \
  -v contract_data:/app/db \
  -v contract_uploads:/app/backend/uploads \
  contract-management-system
```

### 访问系统

打开浏览器访问: http://localhost:8000

## 默认账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 超级管理员 |
| archiver | archiver123 | 档案管理员 |
| employee | emp123 | 普通员工 |

## API文档

启动后端服务后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 许可证

MIT License
