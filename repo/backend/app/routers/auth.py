"""
认证路由模块
"""
import secrets
from fastapi import APIRouter, HTTPException, Depends, Request, Response
from pydantic import BaseModel
from datetime import timedelta
from ..models.schemas import UserLogin, BaseResponse, PasswordChange
from ..database import DESKTOP_TOKEN, get_db_connection, dict_from_row
from ..utils.auth import DESKTOP_COOKIE, DESKTOP_SESSION, active_permissions, verify_password, create_access_token, get_current_user, hash_password
from ..utils.logger import log_operation

router = APIRouter(prefix='/api/auth', tags=['认证'])
desktop_router = APIRouter(prefix='/api/desktop', tags=['本机工作区'])

class DesktopLogin(BaseModel):
    token: str

@desktop_router.post('/session')
def desktop_session(login: DesktopLogin, response: Response):
    if not DESKTOP_TOKEN or not secrets.compare_digest(login.token.encode(), DESKTOP_TOKEN.encode()):
        raise HTTPException(status_code=401, detail='桌面启动凭证无效')
    response.set_cookie(DESKTOP_COOKIE, DESKTOP_SESSION, httponly=True, samesite='strict', path='/api')
    response.headers['Cache-Control'] = 'no-store'
    return {'code': 200}

@router.post('/login')
async def login(user_login: UserLogin, request: Request):
    """用户登录"""
    if DESKTOP_TOKEN:
        raise HTTPException(status_code=403, detail='桌面版请使用本机启动入口')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.*, r.name as role_name, r.code as role_code, r.permissions
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.id
        WHERE u.username = ?
    ''', (user_login.username,))
    user = dict_from_row(cursor.fetchone())
    conn.close()
    
    if not user:
        raise HTTPException(status_code=401, detail='用户名或密码错误')
    
    if not verify_password(user_login.password, user['password']):
        raise HTTPException(status_code=401, detail='用户名或密码错误')
    
    if user['status'] != 1:
        raise HTTPException(status_code=403, detail='账户已被禁用')
    
    # 创建令牌
    access_token = create_access_token(
        data={'sub': str(user['id'])},
        expires_delta=timedelta(hours=24)
    )
    
    # 记录登录日志
    log_operation(user['id'], user['username'], '认证', '登录', '用户登录成功', 
                  request.client.host if request.client else None)
    
    return {
        'code': 200,
        'message': '登录成功',
        'data': {
            'token': access_token,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'real_name': user['real_name'],
                'email': user['email'],
                'phone': user['phone'],
                'role_id': user['role_id'],
                'role_name': user['role_name'],
                'role_code': user['role_code'],
                'permissions': active_permissions(user['permissions'])
            }
        }
    }

@router.post('/logout')
async def logout(request: Request, response: Response, user: dict = Depends(get_current_user)):
    """用户登出"""
    log_operation(user['id'], user['username'], '认证', '登出', '用户登出成功',
                  request.client.host if request and request.client else None)
    response.delete_cookie(DESKTOP_COOKIE, path='/api')
    return {'code': 200, 'message': '登出成功'}

@router.get('/me')
async def get_current_user_info(user: dict = Depends(get_current_user)):
    """获取当前用户信息"""
    return {
        'code': 200,
        'data': {
            'desktop': bool(DESKTOP_TOKEN),
            'id': user['id'],
            'username': user['username'],
            'real_name': user['real_name'],
            'email': user['email'],
            'phone': user['phone'],
            'role_id': user['role_id'],
            'role_name': user['role_name'],
            'role_code': user['role_code'],
            'permissions': user['permissions']
        }
    }

@router.post('/change-password')
async def change_password(password_data: PasswordChange, user: dict = Depends(get_current_user)):
    """修改密码"""
    if DESKTOP_TOKEN:
        raise HTTPException(status_code=403, detail='桌面版使用本机会话')
    if not verify_password(password_data.old_password, user['password']):
        raise HTTPException(status_code=400, detail='原密码错误')
    
    new_password_hash = hash_password(password_data.new_password)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET password = ?, updated_at = ? WHERE id = ?',
                   (new_password_hash, datetime.now().isoformat(), user['id']))
    conn.commit()
    conn.close()
    
    return {'code': 200, 'message': '密码修改成功'}

from datetime import datetime
