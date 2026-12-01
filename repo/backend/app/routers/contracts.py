"""
合同管理路由模块
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Request
from fastapi.responses import FileResponse, StreamingResponse
from typing import Literal, Optional
from datetime import datetime, timedelta
import shutil
from contextlib import closing
from pathlib import PureWindowsPath
from urllib.parse import quote
from uuid import uuid4
from ..attachments import SLOT_FIELDS, SLOT_SUFFIXES, attachment_file, default_original, file_slot, original_files
from ..models.schemas import ContractCreate, ContractUpdate, ContractRenewal, ContractTermination
from ..database import UPLOAD_DIR, get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation, log_contract_operation

router = APIRouter(prefix='/api/contracts', tags=['合同管理'])

def check_slot(filename, kind):
    if kind and file_slot(filename) != kind:
        allowed = '、'.join(SLOT_SUFFIXES[kind])
        raise HTTPException(status_code=400, detail=f'该原件类型仅支持 {allowed} 文件')


def check_attachment(conn, key, kind=None):
    if not key:
        return
    known = conn.execute('SELECT filename FROM attachments WHERE storage_key=?', (key,)).fetchone()
    if not known:
        raise HTTPException(status_code=400, detail='请选择已上传的附件')
    check_slot(known['filename'], kind)
    try:
        attachment_file(key)
    except FileNotFoundError:
        raise HTTPException(status_code=400, detail='附件文件缺失，请重新上传')


def expose_originals(record):
    slots = original_files(record)
    record['originals'] = slots
    for slot, field in SLOT_FIELDS.items():
        record.pop(slot + '_filename')
        record[field] = slots[slot]['path'] if slots[slot] else None
    default = default_original(record, slots)
    record['attachment_path'] = default['path'] if default else None
    record['attachment_filename'] = default['filename'] if default else None
    return record


def changed_attachments(conn, contract, existing):
    slots = original_files(existing)
    changes = {}
    if 'attachment_path' in contract.model_fields_set:
        key = contract.attachment_path or None
        primary = default_original(existing, slots)
        if key != (primary['path'] if primary else None):
            check_attachment(conn, key)
            changes['attachment_path'] = key
            # A single-file client replaces the primary it was shown. Release an old
            # typed alias of that file, while retaining the other independent slot.
            if primary:
                for field in SLOT_FIELDS.values():
                    if field not in contract.model_fields_set and existing[field] == primary['path']:
                        changes[field] = None
    for kind, field in SLOT_FIELDS.items():
        if field not in contract.model_fields_set:
            continue
        key = getattr(contract, field) or None
        previous = slots[kind]['path'] if slots[kind] else None
        if previous == key:
            if key and not existing[field] and 'attachment_path' in changes and key == existing['attachment_path']:
                changes[field] = key
            continue
        check_attachment(conn, key, kind)
        changes[field] = key
        if previous and previous == existing['attachment_path'] and 'attachment_path' not in changes:
            # The old single attachment belongs to this slot. Replace or clear its alias too.
            changes['attachment_path'] = key
    return changes


@router.get('')
async def get_contracts(
    page: int = 1,
    page_size: int = 10,
    name: Optional[str] = None,
    category_id: Optional[int] = None,
    partner_id: Optional[int] = None,
    status: Optional[str] = None,
    user: dict = Depends(require_permission('contract:read'))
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
        SELECT COUNT(*) FROM contract_ledger c WHERE {where_sql}
    ''', params)
    total = cursor.fetchone()[0]
    
    # 获取分页数据
    offset = (page - 1) * page_size
    cursor.execute(f'''
        SELECT c.*, cc.name as category_name
        FROM contract_ledger_files c
        LEFT JOIN contract_categories cc ON c.category_id = cc.id
        WHERE {where_sql}
        ORDER BY c.created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [page_size, offset])
    contracts = [expose_originals(dict(row)) for row in cursor.fetchall()]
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
        FROM contract_ledger c
        LEFT JOIN contract_categories cc ON c.category_id = cc.id
        WHERE c.status = 'active' AND c.expire_date <= ? AND c.expire_date >= ?
        ORDER BY c.expire_date ASC
    ''', (warning_date.isoformat(), today.isoformat()))
    
    warnings = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    return {'code': 200, 'data': warnings, 'warning_days': warning_days}

@router.get('/{contract_id}')
async def get_contract(contract_id: int, user: dict = Depends(require_permission('contract:read'))):
    """获取单个合同详情"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT c.*, cc.name as category_name, p.name as partner_name_full
        FROM contract_ledger_files c
        LEFT JOIN contract_categories cc ON c.category_id = cc.id
        LEFT JOIN partners p ON c.partner_id = p.id
        WHERE c.id = ?
    ''', (contract_id,))
    contract = dict_from_row(cursor.fetchone())
    conn.close()
    
    if not contract:
        raise HTTPException(status_code=404, detail='合同不存在')
    
    return {'code': 200, 'data': expose_originals(contract)}

@router.post('')
async def create_contract(
    contract: ContractCreate,
    user: dict = Depends(require_permission('contract:write'))
):
    """创建合同"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        check_attachment(conn, contract.attachment_path)
        for kind, field in SLOT_FIELDS.items():
            check_attachment(conn, getattr(contract, field), kind)
    except HTTPException:
        conn.close()
        raise
    
    # 检查合同编号是否重复
    cursor.execute('SELECT id FROM contracts WHERE contract_no = ?', (contract.contract_no,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail='合同编号已存在')
    
    # 获取合作方名称
    partner_name = contract.partner_name
    if contract.partner_id:
        cursor.execute('SELECT name FROM partners WHERE id = ?', (contract.partner_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            raise HTTPException(status_code=400, detail='所选合作方不存在')
        partner_name = row[0]
    
    try:
        cursor.execute('''
            INSERT INTO contracts (contract_no, name, category_id, partner_id, partner_name, amount, 
                                   sign_date, expire_date, description, attachment_path, electronic_attachment_path,
                                   scan_attachment_path, status, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
        ''', (contract.contract_no, contract.name, contract.category_id, contract.partner_id,
              partner_name, contract.amount, contract.sign_date, contract.expire_date,
              contract.description, contract.attachment_path or None, contract.electronic_attachment_path or None,
              contract.scan_attachment_path or None, user['id'], datetime.now().isoformat(), datetime.now().isoformat()))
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
    
    cursor.execute('BEGIN IMMEDIATE')
    cursor.execute('''SELECT f.*, stored.status AS stored_status FROM contract_ledger_files f
                      JOIN contracts stored ON stored.id=f.id WHERE f.id=?''', (contract_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='合同不存在')
    
    update_fields = []
    update_values = []
    changes = contract.model_dump(exclude_unset=True, exclude={'attachment_path', *SLOT_FIELDS.values()})
    try:
        changes.update(changed_attachments(conn, contract, existing))
    except HTTPException:
        conn.close()
        raise
    if 'partner_id' in changes:
        if changes['partner_id'] is not None:
            partner = cursor.execute('SELECT name FROM partners WHERE id=?', (changes['partner_id'],)).fetchone()
            if not partner:
                conn.close()
                raise HTTPException(status_code=400, detail='所选合作方不存在')
            changes['partner_name'] = partner[0]
        elif existing['partner_id'] is not None and changes.get('partner_name') == existing['partner_name']:
            changes['partner_name'] = None
    if changes.get('status') == 'expired' and existing['stored_status'] == 'active' and existing['status'] == 'expired':
        del changes['status']
    for field, value in changes.items():
        if field in ('name', 'category_id', 'status') and value is None:
            continue
        update_fields.append(f'{field} = ?')
        update_values.append(value)
    
    if update_fields:
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().isoformat())
        update_values.append(contract_id)
        
        cursor.execute(f'UPDATE contracts SET {", ".join(update_fields)} WHERE id = ?', update_values)
    conn.commit()
    conn.close()
    
    log_contract_operation(contract_id, '修改', f'修改合同: {existing["name"]}', operator_id=user['id'])
    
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
    
    # 旧版本的关联行仅在用户删除对应合同时随之清理。
    legacy_tables = {row[0] for row in cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('borrow_records', 'borrow_requests')"
    )}
    for table in ('borrow_records', 'borrow_requests'):
        if table in legacy_tables:
            cursor.execute(f'DELETE FROM {table} WHERE contract_id = ?', (contract_id,))
    cursor.execute('DELETE FROM contract_logs WHERE contract_id = ?', (contract_id,))
    cursor.execute('DELETE FROM contracts WHERE id = ?', (contract_id,))
    conn.commit()
    conn.close()
    
    log_operation(user['id'], user['username'], '合同', '删除', f'删除合同: {existing["name"]}')
    
    return {'code': 200, 'message': '删除成功'}

@router.post('/upload')
def upload_attachment(
    file: UploadFile = File(...),
    kind: Optional[Literal['electronic', 'scan']] = None,
    user: dict = Depends(require_permission('contract:write'))
):
    """上传合同附件"""
    filename = PureWindowsPath(file.filename or '').name
    if not filename or filename in ('.', '..') or any(ord(char) < 32 for char in filename):
        raise HTTPException(status_code=400, detail='附件名称无效')
    check_slot(filename, kind)
    key = uuid4().hex
    path = UPLOAD_DIR / key
    try:
        with path.open('xb') as buffer:
            shutil.copyfileobj(file.file, buffer)
        with closing(get_db_connection()) as conn, conn:
            conn.execute('INSERT INTO attachments (storage_key, filename) VALUES (?, ?)', (key, filename))
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {'code': 200, 'message': '上传成功', 'data': {'path': key, 'filename': filename}}

@router.get('/{contract_id}/attachment')
def download_attachment(contract_id: int, raw: bool = False, kind: Optional[Literal['electronic', 'scan', 'legacy']] = None,
                        user: dict = Depends(require_permission('contract:read'))):
    with closing(get_db_connection()) as conn:
        row = conn.execute('SELECT * FROM contract_ledger_files WHERE id=?', (contract_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail='合同不存在')
    slots = original_files(row)
    original = slots[kind] if kind else default_original(row, slots)
    if not original:
        raise HTTPException(status_code=404, detail='合同没有附件')
    try:
        path = attachment_file(original['path'])
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail='附件文件缺失')
    filename = original['filename']
    headers = {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'}
    if raw:
        # The UI saves the blob itself. Advertising a second attachment download
        # here can hand the request to a browser download manager before JS reads it.
        headers['X-Original-Filename'] = quote(filename, safe='')
    return FileResponse(path, filename=None if raw else filename,
                        media_type='application/octet-stream', headers=headers)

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
    partner_id: Optional[int] = None,
    status: Optional[str] = None,
    user: dict = Depends(require_permission('statistics:view'))
):
    """按列表的搜索条件导出匹配的所有合同。"""
    from ..utils.export import export_contracts_to_excel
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
    
    cursor.execute(f'''
        SELECT c.*, cc.name as category_name
        FROM contract_ledger c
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
