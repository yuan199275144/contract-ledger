"""
合同管理路由模块
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Request
from fastapi.responses import StreamingResponse
from typing import Optional
from datetime import datetime, timedelta
import os
import shutil
from ..models.schemas import ContractCreate, ContractUpdate, ContractRenewal, ContractTermination
from ..database import get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation, log_contract_operation
from ..utils.export import export_contracts_to_excel

router = APIRouter(prefix='/api/contracts', tags=['合同管理'])

UPLOAD_DIR = '/app/backend/uploads' if os.path.exists('/app') else os.path.join(os.path.dirname(__file__), '..', '..', 'uploads')

def ensure_upload_dir():
    """确保上传目录存在"""
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

@router.get('')
async def get_contracts(
    page: int = 1,
    page_size: int = 10,
    name: Optional[str] = None,
    category_id: Optional[int] = None,
    partner_id: Optional[int] = None,
    status: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """获取合同列表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    if name:
        where_clauses.append('c.name LIKE ?')
        params.append(f'%{name}%')
    if category_id:
        where_clauses.append('c.category_id = ?')
        params.append(category_id)
    if partner_id:
        where_clauses.append('c.partner_id = ?')
        params.append(partner_id)
    if status:
        where_clauses.append('c.status = ?')
        params.append(status)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    # 获取总数
    cursor.execute(f'''
        SELECT COUNT(*) FROM contracts c WHERE {where_sql}
    ''', params)
    total = cursor.fetchone()[0]
    
    # 获取分页数据
    offset = (page - 1) * page_size
    cursor.execute(f'''
        SELECT c.*, cc.name as category_name
        FROM contracts c
        LEFT JOIN contract_categories cc ON c.category_id = cc.id
        WHERE {where_sql}
        ORDER BY c.created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [page_size, offset])
    contracts = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {
        'code': 200,
        'data': contracts,
        'total': total,
        'page': page,
        'page_size': page_size
    }

@router.get('/warnings')
async def get_contract_warnings(user: dict = Depends(get_current_user)):
    """获取到期预警合同"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 获取预警天数设置
    cursor.execute("SELECT setting_value FROM system_settings WHERE setting_key = 'warning_days'")
    row = cursor.fetchone()
    warning_days = int(row[0]) if row else 30
    
    # 查询即将到期的合同
    today = datetime.now().date()
    warning_date = today + timedelta(days=warning_days)
    
    cursor.execute('''
        SELECT c.*, cc.name as category_name
        FROM contracts c
        LEFT JOIN contract_categories cc ON c.category_id = cc.id
        WHERE c.status = 'active' AND c.expire_date <= ? AND c.expire_date >= ?
        ORDER BY c.expire_date ASC
    ''', (warning_date.isoformat(), today.isoformat()))
    
    warnings = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': warnings, 'warning_days': warning_days}

@router.get('/{contract_id}')
async def get_contract(contract_id: int, user: dict = Depends(get_current_user)):
    """获取单个合同详情"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT c.*, cc.name as category_name, p.name as partner_name_full
        FROM contracts c
        LEFT JOIN contract_categories cc ON c.category_id = cc.id
        LEFT JOIN partners p ON c.partner_id = p.id
        WHERE c.id = ?
    ''', (contract_id,))
    contract = dict_from_row(cursor.fetchone())
    conn.close()
    
    if not contract:
        raise HTTPException(status_code=404, detail='合同不存在')
    
    return {'code': 200, 'data': contract}

@router.post('')
async def create_contract(
    contract: ContractCreate,
    user: dict = Depends(require_permission('contract:write'))
):
    """创建合同"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 检查合同编号是否重复
    cursor.execute('SELECT id FROM contracts WHERE contract_no = ?', (contract.contract_no,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail='合同编号已存在')
    
    # 获取合作方名称
    partner_name = contract.partner_name
    if contract.partner_id and not partner_name:
        cursor.execute('SELECT name FROM partners WHERE id = ?', (contract.partner_id,))
        row = cursor.fetchone()
        partner_name = row[0] if row else None
    
    try:
        cursor.execute('''
            INSERT INTO contracts (contract_no, name, category_id, partner_id, partner_name, amount, 
                                   sign_date, expire_date, description, status, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
        ''', (contract.contract_no, contract.name, contract.category_id, contract.partner_id,
              partner_name, contract.amount, contract.sign_date, contract.expire_date,
              contract.description, user['id'], datetime.now().isoformat(), datetime.now().isoformat()))
        contract_id = cursor.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f'创建失败: {str(e)}')
    
    # 记录操作日志
    log_contract_operation(contract_id, '新增', f'新增合同: {contract.name}', operator_id=user['id'])
    log_operation(user['id'], user['username'], '合同', '新增', f'新增合同: {contract.name}')
    
    conn.close()
    return {'code': 200, 'message': '创建成功', 'data': {'id': contract_id}}

@router.put('/{contract_id}')
async def update_contract(
    contract_id: int,
    contract: ContractUpdate,
    user: dict = Depends(require_permission('contract:write'))
):
    """更新合同"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM contracts WHERE id = ?', (contract_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='合同不存在')
    
    update_fields = []
    update_values = []
    
    for field in ['name', 'category_id', 'partner_id', 'partner_name', 'amount', 'sign_date', 'expire_date', 'status', 'description']:
        value = getattr(contract, field, None)
        if value is not None:
            update_fields.append(f'{field} = ?')
            update_values.append(value)
    
    if update_fields:
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().isoformat())
        update_values.append(contract_id)
        
        cursor.execute(f'UPDATE contracts SET {", ".join(update_fields)} WHERE id = ?', update_values)
        conn.commit()
    
    log_contract_operation(contract_id, '修改', f'修改合同: {existing["name"]}', operator_id=user['id'])
    conn.close()
    
    return {'code': 200, 'message': '更新成功'}

@router.delete('/{contract_id}')
async def delete_contract(
    contract_id: int,
    user: dict = Depends(require_permission('contract:delete'))
):
    """删除合同"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM contracts WHERE id = ?', (contract_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='合同不存在')
    
    # 删除关联的借阅申请和记录
    cursor.execute('DELETE FROM borrow_records WHERE contract_id = ?', (contract_id,))
    cursor.execute('DELETE FROM borrow_requests WHERE contract_id = ?', (contract_id,))
    cursor.execute('DELETE FROM contract_logs WHERE contract_id = ?', (contract_id,))
    cursor.execute('DELETE FROM contracts WHERE id = ?', (contract_id,))
    conn.commit()
    conn.close()
    
    log_operation(user['id'], user['username'], '合同', '删除', f'删除合同: {existing["name"]}')
    
    return {'code': 200, 'message': '删除成功'}

@router.post('/upload')
async def upload_attachment(
    file: UploadFile = File(...),
    user: dict = Depends(require_permission('contract:write'))
):
    """上传合同附件"""
    ensure_upload_dir()
    
    # 生成唯一文件名
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    filename = f"{timestamp}_{file.filename}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    
    # 保存文件
    with open(filepath, 'wb') as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {'code': 200, 'message': '上传成功', 'data': {'path': filepath, 'filename': filename}}

@router.post('/renew')
async def renew_contract(
    renewal: ContractRenewal,
    user: dict = Depends(require_permission('contract:write'))
):
    """合同续签"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM contracts WHERE id = ?', (renewal.contract_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='合同不存在')
    
    old_expire = existing['expire_date']
    
    # 更新合同到期日期
    cursor.execute('''
        UPDATE contracts SET expire_date = ?, status = 'active', updated_at = ? WHERE id = ?
    ''', (renewal.new_expire_date, datetime.now().isoformat(), renewal.contract_id))
    
    # 记录续签信息
    cursor.execute('''
        INSERT INTO contract_renewals (original_contract_id, renewal_date, old_expire_date, new_expire_date, remarks, operator_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (renewal.contract_id, datetime.now().date().isoformat(), old_expire, renewal.new_expire_date,
          renewal.remarks, user['id'], datetime.now().isoformat()))
    
    conn.commit()
    
    # 记录操作日志
    log_contract_operation(renewal.contract_id, '续签', 
                           f'合同续签: {old_expire} -> {renewal.new_expire_date}',
                           old_value=old_expire, new_value=renewal.new_expire_date, operator_id=user['id'])
    
    conn.close()
    return {'code': 200, 'message': '续签成功'}

@router.post('/terminate')
async def terminate_contract(
    termination: ContractTermination,
    user: dict = Depends(require_permission('contract:write'))
):
    """合同终止"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM contracts WHERE id = ?', (termination.contract_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='合同不存在')
    
    # 更新合同状态
    cursor.execute('''
        UPDATE contracts SET status = 'terminated', updated_at = ? WHERE id = ?
    ''', (datetime.now().isoformat(), termination.contract_id))
    
    # 记录终止信息
    cursor.execute('''
        INSERT INTO contract_terminations (contract_id, termination_date, reason, operator_id, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (termination.contract_id, termination.termination_date, termination.reason,
          user['id'], datetime.now().isoformat()))
    
    conn.commit()
    
    log_contract_operation(termination.contract_id, '终止', f'合同终止: {termination.reason}', operator_id=user['id'])
    conn.close()
    
    return {'code': 200, 'message': '终止成功'}

@router.post('/{contract_id}/archive')
async def archive_contract(
    contract_id: int,
    user: dict = Depends(require_permission('contract:write'))
):
    """合同归档"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM contracts WHERE id = ?', (contract_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='合同不存在')
    
    cursor.execute('''
        UPDATE contracts SET status = 'archived', updated_at = ? WHERE id = ?
    ''', (datetime.now().isoformat(), contract_id))
    conn.commit()
    
    log_contract_operation(contract_id, '归档', f'合同归档', operator_id=user['id'])
    conn.close()
    
    return {'code': 200, 'message': '归档成功'}

@router.get('/export/excel')
async def export_contracts(
    name: Optional[str] = None,
    category_id: Optional[int] = None,
    status: Optional[str] = None,
    user: dict = Depends(require_permission('statistics:view'))
):
    """导出合同列表到Excel"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    if name:
        where_clauses.append('c.name LIKE ?')
        params.append(f'%{name}%')
    if category_id:
        where_clauses.append('c.category_id = ?')
        params.append(category_id)
    if status:
        where_clauses.append('c.status = ?')
        params.append(status)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    cursor.execute(f'''
        SELECT c.*, cc.name as category_name
        FROM contracts c
        LEFT JOIN contract_categories cc ON c.category_id = cc.id
        WHERE {where_sql}
        ORDER BY c.created_at DESC
    ''', params)
    
    contracts = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    excel_data = export_contracts_to_excel(contracts)
    
    return StreamingResponse(
        iter([excel_data]),
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename=contracts_{datetime.now().strftime("%Y%m%d%H%M%S")}.xlsx'}
    )
