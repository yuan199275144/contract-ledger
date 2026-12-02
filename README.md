# 企业合同档案管理系统

基于 Vue3 + Element Plus + Python + FastAPI + SQLite 构建的企业合同档案管理系统。

Windows 个人版 1.1.10 首次安装和覆盖升级都会在当前用户桌面创建「合同台账」快捷方式。首次打开时选择数据目录，升级继续使用原来的合同和附件。

「合同档案」只展示已录入的合同。新建台账或删除最后一份合同后，档案页显示空状态，可从「新增合同」录入。已有合同可按分类浏览，悬停卡片可预览信息，单击卡片或左侧合同会更新右侧摘要，选中效果会随之移动到当前合同的封面。

一份合同可保存多份 Word 电子档和多份 PDF 扫描件。编辑合同时可继续追加文件。在合同卡片摘要、表格或详情中按文件名选择，即可分别导出上传时的原件。

在「合同档案」切换到表格，可跨页勾选并导出所选合同。清单列出合同名称、原件文件名、金额、到期日期和备注。选择「导出所选 Excel（含原件）」可把合同清单与 Word、PDF 原件一起发给收件人。使用 WPS、微信等工具查看时，可从「更多导出方式」选择「分享包 ZIP（台账和原件）」，收件人解压后即可分别打开清单与原件。

在「系统设置 → 数据备份 → 导出备份 ZIP」可保存整库备份，包含台账数据库、Word 电子档、PDF 扫描件和历史附件。

## 功能模块

### 1. 合同分类管理
- 新增、编辑、删除合同分类
- 支持分类排序
- 分类启用/禁用

### 2. 合同档案管理
- 录入合同信息：合同名称、合作方、签约金额、签约日期、到期日期、合同附件
- 支持增删改查和状态修改
- 合同续签、终止、归档操作

### 3. 合作方管理
- 维护合作企业、联系人、联系方式、所属行业
- 可启用/禁用信息
- 用于合同关联绑定

### 4. 合同续签/终止管理
- 支持合同续签登记
- 提前终止操作
- 归档封存操作
- 自动更新合同状态
- 生成合同流水台账

### 5. 合同到期预警与流水台账
- 工作台和到期预警页可查看即将到期的合同。
- 「流水台账」按新增、修改、续签、终止、归档、删除六类操作记录合同历史，可按操作类型筛选。在册合同可打开详情，删除后可从「查看该合同流水」回看这份合同的记录。
- 旧版删除记录若缺少合同编号和档案 ID，升级后可在全部流水中按名称和时间查阅。首次升级旧流水表前，系统会自动将数据库快照保存到所选数据目录的 `backup` 文件夹。

### 6. 网页版角色权限管理
- 超级管理员：全部权限
- 档案管理员：档案维护
- 普通员工：查阅合同

### 7. 数据统计查询
- 按时间、合同类型、合作方统计
- 合同数量、金额汇总
- 到期占比排行
- 支持报表查看和Excel导出

### 8. 系统基础设置
- 修改登录密码
- 系统基础参数配置
- 数据备份
- 操作日志查看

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
