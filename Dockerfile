# 企业合同档案管理系统 Dockerfile
# 前后端+数据库一体化镜像

# ==================== 阶段1: 前端构建 ====================
FROM public.ecr.aws/docker/library/node:18-alpine AS frontend-builder

WORKDIR /build

COPY repo/frontend/package.json ./

RUN npm config set registry https://registry.npmmirror.com && npm install

COPY repo/frontend ./

RUN npm run build

# ==================== 阶段2: 最终运行镜像 ====================
FROM public.ecr.aws/docker/library/python:3.11-slim

LABEL maintainer="Contract Management System"
LABEL version="1.0.0"

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV TZ=Asia/Shanghai

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    sqlite3 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 创建目录结构
RUN mkdir -p /app/frontend /app/backend /app/db /app/backend/uploads

# 复制后端代码
COPY repo/backend/requirements.txt /app/backend/

# 安装Python依赖
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple \
    && pip install --no-cache-dir -r /app/backend/requirements.txt

# 复制后端应用代码
COPY repo/backend /app/backend

# 复制数据库初始化脚本
COPY repo/db /app/db

# 从前端构建阶段复制构建产物
COPY --from=frontend-builder /build/dist /app/frontend

# 初始化数据库
RUN cd /app/db && python init_db.py

# 创建启动脚本
RUN echo '#!/bin/sh' > /app/start.sh \
    && echo 'cd /app/db && python init_db.py' >> /app/start.sh \
    && echo 'cd /app/backend && exec uvicorn main:app --host 0.0.0.0 --port 8000' >> /app/start.sh \
    && chmod +x /app/start.sh

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# 启动命令
CMD ["/bin/sh", "/app/start.sh"]
