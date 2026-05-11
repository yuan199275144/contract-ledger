"""
合同分类路由模块
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime
from ..models.schemas import CategoryCreate, CategoryUpdate, BaseResponse
from ..database import get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation

router = APIRouter(prefix='/api/categories', tags=['合同分类'])

@router.get('')
async def get_categories(
    status: Optional[int] = None,
    user: dict = Depends(get_current_user)
):
    """获取合同分类列表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if status is not None:
        cursor.execute('SELECT * FROM contract_categories WHERE status = ? ORDER BY sort_order', (status,))
    else:
        cursor.execute('SELECT * FROM contract_categories ORDER BY sort_order')
    
    categories = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': categories}

@router.get('/{category_id}')
async def get_category(category_id: int, user: dict = Depends(get_current_user)):
    """获取单个合同分类"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM contract_categories WHERE id = ?', (category_id,))
    category = dict_from_row(cursor.fetchone())
    conn.close()
    
    if not category:
        raise HTTPException(status_code=404, detail='分类不存在')
    
    return {'code': 200, 'data': category}

@router.post('')
async def create_category(
    category: CategoryCreate,
    user: dict = Depends(require_permission('category:manage'))
):
    """创建合同分类"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO contract_categories (name, code, description, sort_order, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 1, ?, ?)
        ''', (category.name, category.code, category.description, category.sort_order, 
              datetime.now().isoformat(), datetime.now().isoformat()))
        category_id = cursor.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f'创建失败: {str(e)}')
    
    log_operation(user['id'], user['username'], '合同分类', '新增', f'新增分类: {category.name}')
    
    conn.close()
    return {'code': 200, 'message': '创建成功', 'data': {'id': category_id}}

@router.put('/{category_id}')
async def update_category(
    category_id: int,
    category: CategoryUpdate,
    user: dict = Depends(require_permission('category:manage'))
):
    """更新合同分类"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM contract_categories WHERE id = ?', (category_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='分类不存在')
    
    update_fields = []
    update_values = []
    
    if category.name is not None:
        update_fields.append('name = ?')
        update_values.append(category.name)
    if category.code is not None:
        update_fields.append('code = ?')
        update_values.append(category.code)
    if category.description is not None:
        update_fields.append('description = ?')
        update_values.append(category.description)
    if category.sort_order is not None:
        update_fields.append('sort_order = ?')
        update_values.append(category.sort_order)
    if category.status is not None:
        update_fields.append('status = ?')
        update_values.append(category.status)
    
    if update_fields:
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().isoformat())
        update_values.append(category_id)
        
        cursor.execute(f'UPDATE contract_categories SET {", ".join(update_fields)} WHERE id = ?', update_values)
        conn.commit()
    
    conn.close()
    log_operation(user['id'], user['username'], '合同分类', '修改', f'修改分类: {existing["name"]}')
    
    return {'code': 200, 'message': '更新成功'}

@router.delete('/{category_id}')
async def delete_category(
    category_id: int,
    user: dict = Depends(require_permission('category:manage'))
):
    """删除合同分类"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM contract_categories WHERE id = ?', (category_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='分类不存在')
    
    # 检查是否有关联合同
    cursor.execute('SELECT COUNT(*) FROM contracts WHERE category_id = ?', (category_id,))
    count = cursor.fetchone()[0]
    if count > 0:
        conn.close()
        raise HTTPException(status_code=400, detail='该分类下存在合同，无法删除')
    
    cursor.execute('DELETE FROM contract_categories WHERE id = ?', (category_id,))
    conn.commit()
    conn.close()
    
    log_operation(user['id'], user['username'], '合同分类', '删除', f'删除分类: {existing["name"]}')
    
    return {'code': 200, 'message': '删除成功'}
