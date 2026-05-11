# 企业合同档案管理系统 - 后端

基于 FastAPI + SQLite 构建的企业合同档案管理系统后端服务。

## 技术栈

- Python 3.9+
- FastAPI
- SQLite
- Pydantic

## 安装依赖

```bash
pip install -r requirements.txt
```

## 初始化数据库

```bash
cd ../db
python init_db.py
```

## 启动服务

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## API文档

启动服务后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 默认账号

- 超级管理员: admin / admin123
- 档案管理员: archiver / archiver123
- 普通员工: employee / emp123
