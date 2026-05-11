"""
合作方路由模块
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime
from ..models.schemas import PartnerCreate, PartnerUpdate
from ..database import get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation

router = APIRouter(prefix='/api/partners', tags=['合作方管理'])

@router.get('')
async def get_partners(
    page: int = 1,
    page_size: int = 10,
    name: Optional[str] = None,
    status: Optional[int] = None,
    user: dict = Depends(get_current_user)
):
    """获取合作方列表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    if name:
        where_clauses.append('name LIKE ?')
        params.append(f'%{name}%')
    if status is not None:
        where_clauses.append('status = ?')
        params.append(status)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    # 获取总数
    cursor.execute(f'SELECT COUNT(*) FROM partners WHERE {where_sql}', params)
    total = cursor.fetchone()[0]
    
    # 获取分页数据
    offset = (page - 1) * page_size
    cursor.execute(f'SELECT * FROM partners WHERE {where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?', 
                   params + [page_size, offset])
    partners = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {
        'code': 200,
        'data': partners,
        'total': total,
        'page': page,
        'page_size': page_size
    }

@router.get('/all')
async def get_all_partners(user: dict = Depends(get_current_user)):
    """获取所有启用的合作方（下拉选择用）"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, contact_person, contact_phone FROM partners WHERE status = 1 ORDER BY name')
    partners = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': partners}

@router.get('/{partner_id}')
async def get_partner(partner_id: int, user: dict = Depends(get_current_user)):
    """获取单个合作方"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM partners WHERE id = ?', (partner_id,))
    partner = dict_from_row(cursor.fetchone())
    conn.close()
    
    if not partner:
        raise HTTPException(status_code=404, detail='合作方不存在')
    
    return {'code': 200, 'data': partner}

@router.post('')
async def create_partner(
    partner: PartnerCreate,
    user: dict = Depends(require_permission('partner:manage'))
):
    """创建合作方"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO partners (name, contact_person, contact_phone, contact_email, industry, address, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
        ''', (partner.name, partner.contact_person, partner.contact_phone, partner.contact_email,
              partner.industry, partner.address, datetime.now().isoformat(), datetime.now().isoformat()))
        partner_id = cursor.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f'创建失败: {str(e)}')
    
    log_operation(user['id'], user['username'], '合作方', '新增', f'新增合作方: {partner.name}')
    conn.close()
    
    return {'code': 200, 'message': '创建成功', 'data': {'id': partner_id}}

@router.put('/{partner_id}')
async def update_partner(
    partner_id: int,
    partner: PartnerUpdate,
    user: dict = Depends(require_permission('partner:manage'))
):
    """更新合作方"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM partners WHERE id = ?', (partner_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='合作方不存在')
    
    update_fields = []
    update_values = []
    
    for field in ['name', 'contact_person', 'contact_phone', 'contact_email', 'industry', 'address', 'status']:
        value = getattr(partner, field, None)
        if value is not None:
            update_fields.append(f'{field} = ?')
            update_values.append(value)
    
    if update_fields:
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().isoformat())
        update_values.append(partner_id)
        
        cursor.execute(f'UPDATE partners SET {", ".join(update_fields)} WHERE id = ?', update_values)
        conn.commit()
    
    conn.close()
    log_operation(user['id'], user['username'], '合作方', '修改', f'修改合作方: {existing["name"]}')
    
    return {'code': 200, 'message': '更新成功'}

@router.delete('/{partner_id}')
async def delete_partner(
    partner_id: int,
    user: dict = Depends(require_permission('partner:manage'))
):
    """删除合作方"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM partners WHERE id = ?', (partner_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='合作方不存在')
    
    # 检查是否有关联合同
    cursor.execute('SELECT COUNT(*) FROM contracts WHERE partner_id = ?', (partner_id,))
    count = cursor.fetchone()[0]
    if count > 0:
        conn.close()
        raise HTTPException(status_code=400, detail='该合作方存在关联合同，无法删除')
    
    cursor.execute('DELETE FROM partners WHERE id = ?', (partner_id,))
    conn.commit()
    conn.close()
    
    log_operation(user['id'], user['username'], '合作方', '删除', f'删除合作方: {existing["name"]}')
    
    return {'code': 200, 'message': '删除成功'}
