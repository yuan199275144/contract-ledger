"""
借阅管理路由模块
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime
from ..models.schemas import BorrowRequestCreate, BorrowApproval
from ..database import get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation, log_contract_operation

router = APIRouter(prefix='/api/borrow', tags=['借阅管理'])

@router.get('/requests')
async def get_borrow_requests(
    page: int = 1,
    page_size: int = 10,
    status: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """获取借阅申请列表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    # 普通员工只能看自己的申请
    if user['role_code'] == 'employee':
        where_clauses.append('br.user_id = ?')
        params.append(user['id'])
    
    if status:
        where_clauses.append('br.status = ?')
        params.append(status)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    # 获取总数
    cursor.execute(f'SELECT COUNT(*) FROM borrow_requests br WHERE {where_sql}', params)
    total = cursor.fetchone()[0]
    
    # 获取分页数据
    offset = (page - 1) * page_size
    cursor.execute(f'''
        SELECT br.*, c.name as contract_name, c.contract_no, u.real_name as user_name,
               a.real_name as approver_name
        FROM borrow_requests br
        LEFT JOIN contracts c ON br.contract_id = c.id
        LEFT JOIN users u ON br.user_id = u.id
        LEFT JOIN users a ON br.approved_by = a.id
        WHERE {where_sql}
        ORDER BY br.created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [page_size, offset])
    
    requests = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {
        'code': 200,
        'data': requests,
        'total': total,
        'page': page,
        'page_size': page_size
    }

@router.post('/apply')
async def create_borrow_request(
    request: BorrowRequestCreate,
    user: dict = Depends(get_current_user)
):
    """提交借阅申请"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 检查合同是否存在
    cursor.execute('SELECT * FROM contracts WHERE id = ?', (request.contract_id,))
    contract = dict_from_row(cursor.fetchone())
    if not contract:
        conn.close()
        raise HTTPException(status_code=404, detail='合同不存在')
    
    # 检查是否已有未完成的借阅申请
    cursor.execute('''
        SELECT id FROM borrow_requests 
        WHERE contract_id = ? AND user_id = ? AND status IN ('pending', 'approved', 'borrowed')
    ''', (request.contract_id, user['id']))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail='您已有该合同的待处理借阅申请')
    
    try:
        cursor.execute('''
            INSERT INTO borrow_requests (contract_id, user_id, purpose, return_date, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'pending', ?, ?)
        ''', (request.contract_id, user['id'], request.purpose, request.return_date,
              datetime.now().isoformat(), datetime.now().isoformat()))
        request_id = cursor.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f'申请失败: {str(e)}')
    
    log_operation(user['id'], user['username'], '借阅', '申请', f'申请借阅合同: {contract["name"]}')
    conn.close()
    
    return {'code': 200, 'message': '申请提交成功', 'data': {'id': request_id}}

@router.post('/approve')
async def approve_borrow_request(
    approval: BorrowApproval,
    user: dict = Depends(require_permission('borrow:approve'))
):
    """审批借阅申请"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT br.*, c.name as contract_name
        FROM borrow_requests br
        LEFT JOIN contracts c ON br.contract_id = c.id
        WHERE br.id = ?
    ''', (approval.request_id,))
    request = dict_from_row(cursor.fetchone())
    
    if not request:
        conn.close()
        raise HTTPException(status_code=404, detail='借阅申请不存在')
    
    if request['status'] != 'pending':
        conn.close()
        raise HTTPException(status_code=400, detail='该申请已处理')
    
    if approval.approved:
        # 同意申请
        cursor.execute('''
            UPDATE borrow_requests 
            SET status = 'approved', approved_by = ?, approved_at = ?, updated_at = ?
            WHERE id = ?
        ''', (user['id'], datetime.now().isoformat(), datetime.now().isoformat(), approval.request_id))
        
        # 创建借阅记录
        cursor.execute('''
            INSERT INTO borrow_records (request_id, contract_id, user_id, borrow_date, status, created_at)
            VALUES (?, ?, ?, ?, 'borrowed', ?)
        ''', (approval.request_id, request['contract_id'], request['user_id'],
              datetime.now().isoformat(), datetime.now().isoformat()))
        
        log_contract_operation(request['contract_id'], '借阅审批', f'同意借阅申请', operator_id=user['id'])
    else:
        # 驳回申请
        if not approval.reject_reason:
            conn.close()
            raise HTTPException(status_code=400, detail='驳回需要填写原因')
        
        cursor.execute('''
            UPDATE borrow_requests 
            SET status = 'rejected', reject_reason = ?, approved_by = ?, approved_at = ?, updated_at = ?
            WHERE id = ?
        ''', (approval.reject_reason, user['id'], datetime.now().isoformat(), 
              datetime.now().isoformat(), approval.request_id))
        
        log_contract_operation(request['contract_id'], '借阅审批', f'驳回借阅申请: {approval.reject_reason}', operator_id=user['id'])
    
    conn.commit()
    conn.close()
    
    log_operation(user['id'], user['username'], '借阅', '审批', 
                  f'{"同意" if approval.approved else "驳回"}借阅申请: {request["contract_name"]}')
    
    return {'code': 200, 'message': '审批成功'}

@router.get('/records')
async def get_borrow_records(
    page: int = 1,
    page_size: int = 10,
    status: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """获取借阅记录列表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    where_clauses = []
    params = []
    
    # 普通员工只能看自己的记录
    if user['role_code'] == 'employee':
        where_clauses.append('br.user_id = ?')
        params.append(user['id'])
    
    if status:
        where_clauses.append('br.status = ?')
        params.append(status)
    
    where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'
    
    # 获取总数
    cursor.execute(f'SELECT COUNT(*) FROM borrow_records br WHERE {where_sql}', params)
    total = cursor.fetchone()[0]
    
    # 获取分页数据
    offset = (page - 1) * page_size
    cursor.execute(f'''
        SELECT br.*, c.name as contract_name, c.contract_no, u.real_name as user_name
        FROM borrow_records br
        LEFT JOIN contracts c ON br.contract_id = c.id
        LEFT JOIN users u ON br.user_id = u.id
        WHERE {where_sql}
        ORDER BY br.created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [page_size, offset])
    
    records = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {
        'code': 200,
        'data': records,
        'total': total,
        'page': page,
        'page_size': page_size
    }

@router.post('/return/{record_id}')
async def return_contract(
    record_id: int,
    user: dict = Depends(require_permission('borrow:approve'))
):
    """归还合同"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT br.*, c.name as contract_name
        FROM borrow_records br
        LEFT JOIN contracts c ON br.contract_id = c.id
        WHERE br.id = ?
    ''', (record_id,))
    record = dict_from_row(cursor.fetchone())
    
    if not record:
        conn.close()
        raise HTTPException(status_code=404, detail='借阅记录不存在')
    
    if record['status'] != 'borrowed':
        conn.close()
        raise HTTPException(status_code=400, detail='该记录已归还')
    
    # 更新借阅记录
    cursor.execute('''
        UPDATE borrow_records 
        SET status = 'returned', actual_return_date = ?
        WHERE id = ?
    ''', (datetime.now().isoformat(), record_id))
    
    # 更新借阅申请状态
    cursor.execute('''
        UPDATE borrow_requests SET status = 'returned', updated_at = ? WHERE id = ?
    ''', (datetime.now().isoformat(), record['request_id']))
    
    conn.commit()
    
    log_contract_operation(record['contract_id'], '归还', f'合同归还', operator_id=user['id'])
    log_operation(user['id'], user['username'], '借阅', '归还', f'归还合同: {record["contract_name"]}')
    
    conn.close()
    return {'code': 200, 'message': '归还成功'}
