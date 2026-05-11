"""
企业合同档案管理系统 - FastAPI主应用
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
import sys

# 添加路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.routers import auth, categories, partners, contracts, borrow, statistics, users, system
from app.database import get_db_path

# 创建FastAPI应用
app = FastAPI(
    title='企业合同档案管理系统',
    description='企业合同档案管理系统API',
    version='1.0.0'
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 注册路由
app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(partners.router)
app.include_router(contracts.router)
app.include_router(borrow.router)
app.include_router(statistics.router)
app.include_router(users.router)
app.include_router(system.router)

# 静态文件服务（上传的附件）
UPLOAD_DIR = '/app/backend/uploads' if os.path.exists('/app') else os.path.join(os.path.dirname(__file__), 'uploads')
if os.path.exists(UPLOAD_DIR):
    app.mount('/uploads', StaticFiles(directory=UPLOAD_DIR), name='uploads')

# 健康检查
@app.get('/api/health')
async def health_check():
    return {'status': 'ok', 'message': '服务运行正常'}

# 根路径
@app.get('/')
async def root():
    # 生产环境优先返回前端入口文件
    frontend_index = '/app/frontend/index.html'
    if os.path.exists(frontend_index):
        return FileResponse(frontend_index)
    return {'message': '企业合同档案管理系统API', 'version': '1.0.0'}

# 前端静态文件服务（生产环境）
FRONTEND_DIR = '/app/frontend'
if os.path.exists(FRONTEND_DIR):
    app.mount('/assets', StaticFiles(directory=os.path.join(FRONTEND_DIR, 'assets')), name='assets')
    
    @app.get('/{path:path}')
    async def serve_frontend(path: str):
        """服务前端静态文件"""
        file_path = os.path.join(FRONTEND_DIR, path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIR, 'index.html'))

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
