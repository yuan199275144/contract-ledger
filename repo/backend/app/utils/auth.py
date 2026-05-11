"""
认证工具模块
"""
import hashlib
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from ..database import get_db_connection, dict_from_row

# JWT配置
SECRET_KEY = os.environ.get('SECRET_KEY', 'contract_management_secret_key_2024')
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_HOURS = 24

security = HTTPBearer()

def hash_password(password: str) -> str:
    """密码哈希"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return hash_password(plain_password) == hashed_password

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """创建访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """解码令牌"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """获取当前用户"""
    token = credentials.credentials
    payload = decode_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='无效的认证令牌',
            headers={'WWW-Authenticate': 'Bearer'},
        )
    
    user_id = payload.get('sub')
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='无效的认证令牌',
            headers={'WWW-Authenticate': 'Bearer'},
        )
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.*, r.name as role_name, r.code as role_code, r.permissions
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.id
        WHERE u.id = ? AND u.status = 1
    ''', (int(user_id),))
    user = dict_from_row(cursor.fetchone())
    conn.close()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='用户不存在或已禁用',
            headers={'WWW-Authenticate': 'Bearer'},
        )
    
    return user

def check_permission(user: Dict[str, Any], permission: str) -> bool:
    """检查用户权限"""
    if user.get('role_code') == 'super_admin':
        return True
    
    permissions = user.get('permissions', '')
    if permissions == 'all':
        return True
    
    permission_list = permissions.split(',')
    return permission in permission_list

def require_permission(permission: str):
    """权限装饰器"""
    def decorator(user: Dict[str, Any] = Depends(get_current_user)):
        if not check_permission(user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='没有权限执行此操作'
            )
        return user
    return decorator
