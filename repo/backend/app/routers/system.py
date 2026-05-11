"""
系统设置路由模块
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime
import os
import shutil
from ..models.schemas import SystemSettingUpdate
from ..database import get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation

router = APIRouter(prefix='/api/system', tags=['系统设置'])

@router.get('/settings')
async def get_system_settings(user: dict = Depends(get_current_user)):
    """获取系统设置"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT setting_key, setting_value, description FROM system_settings')
    settings = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    # 转换为字典格式
    settings_dict = {s['setting_key']: s['setting_value'] for s in settings}
    
    return {'code': 200, 'data': settings_dict}

@router.put('/settings')
async def update_system_setting(
    setting: SystemSettingUpdate,
    user: dict = Depends(require_permission('settings:manage'))
):
    """更新系统设置"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM system_settings WHERE setting_key = ?', (setting.setting_key,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail='设置项不存在')
    
    cursor.execute('''
        UPDATE system_settings SET setting_value = ?, updated_at = ? WHERE setting_key = ?
    ''', (setting.setting_value, datetime.now().isoformat(), setting.setting_key))
    conn.commit()
    conn.close()
    
    log_operation(user['id'], user['username'], '系统设置', '修改', f'修改设置: {setting.setting_key}')
    
    return {'code': 200, 'message': '更新成功'}

@router.get('/logs')
async def get_operation_logs(
    page: int = 1,
    page_size: int = 20,
    module: Optional[str] = None,
    username: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: dict = Depends(require_permission('settings:manage'))
):
    """获取操作日志"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    if module:
        where_clauses.append('module = ?')
        params.append(module)
    if username:
        where_clauses.append('username LIKE ?')
        params.append(f'%{username}%')
    if start_date:
        where_clauses.append('created_at >= ?')
        params.append(start_date)
    if end_date:
        where_clauses.append('created_at <= ?')
        params.append(end_date)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    # 获取总数
    cursor.execute(f'SELECT COUNT(*) FROM operation_logs WHERE {where_sql}', params)
    total = cursor.fetchone()[0]
    
    # 获取分页数据
    offset = (page - 1) * page_size
    cursor.execute(f'''
        SELECT * FROM operation_logs
        WHERE {where_sql}
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [page_size, offset])
    
    logs = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {
        'code': 200,
        'data': logs,
        'total': total,
        'page': page,
        'page_size': page_size
    }

@router.post('/backup')
async def backup_database(user: dict = Depends(require_permission('settings:manage'))):
    """备份数据库"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 获取备份路径设置
    cursor.execute("SELECT setting_value FROM system_settings WHERE setting_key = 'backup_path'")
    row = cursor.fetchone()
    backup_path = row[0] if row else '/app/db/backup'
    conn.close()
    
    # 确保备份目录存在
    if not os.path.exists(backup_path):
        os.makedirs(backup_path)
    
    # 生成备份文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = os.path.join(backup_path, f'contract_management_{timestamp}.db')
    
    # 复制数据库文件
    db_path = '/app/db/contract_management.db' if os.path.exists('/app/db') else os.path.join(os.path.dirname(__file__), '..', '..', 'db', 'contract_management.db')
    
    if os.path.exists(db_path):
        shutil.copy2(db_path, backup_file)
        log_operation(user['id'], user['username'], '系统设置', '备份', f'数据库备份: {backup_file}')
        return {'code': 200, 'message': '备份成功', 'data': {'backup_file': backup_file}}
    else:
        raise HTTPException(status_code=404, detail='数据库文件不存在')

@router.get('/info')
async def get_system_info(user: dict = Depends(get_current_user)):
    """获取系统信息"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 统计各类数据数量
    cursor.execute('SELECT COUNT(*) FROM users')
    user_count = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM contracts')
    contract_count = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM partners')
    partner_count = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM contract_categories')
    category_count = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        'code': 200,
        'data': {
            'user_count': user_count,
            'contract_count': contract_count,
            'partner_count': partner_count,
            'category_count': category_count,
            'version': '1.0.0'
        }
    }
