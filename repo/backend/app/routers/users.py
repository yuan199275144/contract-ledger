"""
用户管理路由模块
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime
from ..models.schemas import UserCreate, UserUpdate
from ..database import get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission, hash_password
from ..utils.logger import log_operation

router = APIRouter(prefix='/api/users', tags=['用户管理'])

@router.get('')
async def get_users(
    page: int = 1,
    page_size: int = 10,
    username: Optional[str] = None,
    role_id: Optional[int] = None,
    status: Optional[int] = None,
    user: dict = Depends(require_permission('settings:manage'))
):
    """获取用户列表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    if username:
        where_clauses.append('u.username LIKE ?')
        params.append(f'%{username}%')
    if role_id:
        where_clauses.append('u.role_id = ?')
        params.append(role_id)
    if status is not None:
        where_clauses.append('u.status = ?')
        params.append(status)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    # 获取总数
    cursor.execute(f'SELECT COUNT(*) FROM users u WHERE {where_sql}', params)
    total = cursor.fetchone()[0]
    
    # 获取分页数据
    offset = (page - 1) * page_size
    cursor.execute(f'''
        SELECT u.id, u.username, u.real_name, u.email, u.phone, u.role_id, u.status, u.created_at,
               r.name as role_name
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.id
        WHERE {where_sql}
        ORDER BY u.created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [page_size, offset])
    
    users = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {
        'code': 200,
        'data': users,
        'total': total,
        'page': page,
        'page_size': page_size
    }

@router.get('/{user_id}')
async def get_user(user_id: int, user: dict = Depends(require_permission('settings:manage'))):
    """获取单个用户"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.id, u.username, u.real_name, u.email, u.phone, u.role_id, u.status, u.created_at,
               r.name as role_name
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.id
        WHERE u.id = ?
    ''', (user_id,))
    user_data = dict_from_row(cursor.fetchone())
    conn.close()
    
    if not user_data:
        raise HTTPException(status_code=404, detail='用户不存在')
    
    return {'code': 200, 'data': user_data}

@router.post('')
async def create_user(
    user_data: UserCreate,
    user: dict = Depends(require_permission('settings:manage'))
):
    """创建用户"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 检查用户名是否已存在
    cursor.execute('SELECT id FROM users WHERE username = ?', (user_data.username,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail='用户名已存在')
    
    password_hash = hash_password(user_data.password)
    
    try:
        cursor.execute('''
            INSERT INTO users (username, password, real_name, email, phone, role_id, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
        ''', (user_data.username, password_hash, user_data.real_name, user_data.email,
              user_data.phone, user_data.role_id, datetime.now().isoformat(), datetime.now().isoformat()))
        new_user_id = cursor.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f'创建失败: {str(e)}')
    
    log_operation(user['id'], user['username'], '用户', '新增', f'新增用户: {user_data.username}')
    conn.close()
    
    return {'code': 200, 'message': '创建成功', 'data': {'id': new_user_id}}

@router.put('/{user_id}')
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    user: dict = Depends(require_permission('settings:manage'))
):
    """更新用户"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='用户不存在')
    
    update_fields = []
    update_values = []
    
    for field in ['real_name', 'email', 'phone', 'role_id', 'status']:
        value = getattr(user_data, field, None)
        if value is not None:
            update_fields.append(f'{field} = ?')
            update_values.append(value)
    
    if update_fields:
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().isoformat())
        update_values.append(user_id)
        
        cursor.execute(f'UPDATE users SET {", ".join(update_fields)} WHERE id = ?', update_values)
        conn.commit()
    
    log_operation(user['id'], user['username'], '用户', '修改', f'修改用户: {existing["username"]}')
    conn.close()
    
    return {'code': 200, 'message': '更新成功'}

@router.delete('/{user_id}')
async def delete_user(
    user_id: int,
    user: dict = Depends(require_permission('settings:manage'))
):
    """删除用户"""
    if user_id == user['id']:
        raise HTTPException(status_code=400, detail='不能删除自己')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='用户不存在')
    
    # 检查是否有关联数据
    cursor.execute('SELECT COUNT(*) FROM contracts WHERE created_by = ?', (user_id,))
    if cursor.fetchone()[0] > 0:
        conn.close()
        raise HTTPException(status_code=400, detail='该用户有关联合同数据，无法删除')
    
    cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    
    log_operation(user['id'], user['username'], '用户', '删除', f'删除用户: {existing["username"]}')
    
    return {'code': 200, 'message': '删除成功'}

@router.post('/{user_id}/reset-password')
async def reset_user_password(
    user_id: int,
    user: dict = Depends(require_permission('settings:manage'))
):
    """重置用户密码"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='用户不存在')
    
    # 重置密码为默认密码
    default_password = hash_password('123456')
    cursor.execute('UPDATE users SET password = ?, updated_at = ? WHERE id = ?',
                   (default_password, datetime.now().isoformat(), user_id))
    conn.commit()
    conn.close()
    
    log_operation(user['id'], user['username'], '用户', '重置密码', f'重置用户密码: {existing["username"]}')
    
    return {'code': 200, 'message': '密码已重置为: 123456'}

@router.get('/roles/all')
async def get_all_roles(user: dict = Depends(get_current_user)):
    """获取所有角色（下拉选择用）"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, code FROM roles ORDER BY id')
    roles = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': roles}
