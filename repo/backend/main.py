"""企业合同档案管理系统 API 和本机前端。"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.database import DESKTOP_TOKEN
from app.routers import auth, categories, partners, contracts, statistics, system
from app.schema import init_database, init_default_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    init_default_data()
    yield


app = FastAPI(title='合同台账', version='1.1.10', lifespan=lifespan)

if DESKTOP_TOKEN:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1', 'localhost'])

    @app.middleware('http')
    async def same_origin(request: Request, call_next):
        origin = request.headers.get('origin')
        if request.method not in ('GET', 'HEAD') and origin and origin != str(request.base_url).rstrip('/'):
            return JSONResponse({'detail': '仅允许本机同源操作'}, status_code=403)
        return await call_next(request)

    app.include_router(auth.desktop_router)
else:
    from app.routers import users

    app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=True,
                       allow_methods=['*'], allow_headers=['*'])
    app.include_router(users.router)

for router in (auth.router, categories.router, partners.router, contracts.router,
               statistics.router, system.router):
    app.include_router(router)


@app.get('/api/health')
async def health_check():
    return {'status': 'ok', 'message': '服务运行正常', 'desktop': bool(DESKTOP_TOKEN)}


FRONTEND_DIR = Path(os.environ.get('CONTRACT_LEDGER_FRONTEND_DIR') or '/app/frontend').resolve()
if (FRONTEND_DIR / 'index.html').is_file():
    if (FRONTEND_DIR / 'assets').is_dir():
        app.mount('/assets', StaticFiles(directory=FRONTEND_DIR / 'assets'), name='assets')

    @app.get('/{path:path}')
    async def serve_frontend(path: str):
        if path.split('/', 1)[0] in ('api', 'uploads'):
            raise HTTPException(status_code=404)
        candidate = (FRONTEND_DIR / path).resolve()
        if not candidate.is_relative_to(FRONTEND_DIR):
            raise HTTPException(status_code=404)
        return FileResponse(candidate if candidate.is_file() else FRONTEND_DIR / 'index.html')
else:
    @app.get('/')
    async def root():
        return {'message': '企业合同档案管理系统API', 'version': app.version}


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1' if DESKTOP_TOKEN else '0.0.0.0', port=8000)
