"""
合同管理路由模块
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Request
from fastapi.responses import FileResponse, StreamingResponse
from typing import Literal, Optional
from datetime import datetime, timedelta
import shutil
from contextlib import closing, contextmanager
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from urllib.parse import quote
from uuid import uuid4
from ..attachments import SLOT_FIELDS, SLOT_SUFFIXES, attachment_file, default_original, file_slot, read_originals, store_originals
from ..models.schemas import ContractCreate, ContractUpdate, ContractRenewal, ContractTermination, ContractExportSelection
from ..database import UPLOAD_DIR, get_db_connection, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import write_operation, log_contract_operation

router = APIRouter(prefix='/api/contracts', tags=['合同管理'])


@contextmanager
def contract_transaction():
    with closing(get_db_connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        yield conn


def stored_contract(conn, contract_id):
    row = conn.execute('SELECT * FROM contracts WHERE id=?', (contract_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail='合同不存在')
    return row

def check_slot(filename, kind):
    if kind and file_slot(filename) != kind:
        allowed = '、'.join(SLOT_SUFFIXES[kind])
        raise HTTPException(status_code=400, detail=f'该原件类型仅支持 {allowed} 文件')


def check_attachment(conn, key, kind=None):
    known = conn.execute('SELECT filename FROM attachments WHERE storage_key=?', (key,)).fetchone()
    if not known:
        raise HTTPException(status_code=400, detail='请选择已上传的附件')
    check_slot(known['filename'], kind)
    try:
        attachment_file(key)
    except FileNotFoundError:
        raise HTTPException(status_code=400, detail='附件文件缺失，请重新上传')
    return {'path': key, 'filename': known['filename']}


def expose_originals(record, files):
    record['original_files'] = files
    slots = {kind: items[0] if items else None for kind, items in files.items()}
    record['originals'] = slots
    for slot, field in SLOT_FIELDS.items():
        record[field] = slots[slot]['path'] if slots[slot] else None
    default = default_original(record['attachment_path'], files)
    record['attachment_path'] = default['path'] if default else None
    record['attachment_filename'] = default['filename'] if default else None
    return record


def remove_originals(files, keys):
    if keys:
        for kind, items in files.items():
            files[kind] = [item for item in items if item['path'] not in keys]


def apply_single_file_fields(conn, contract, files, primary_key):
    """Old clients replace the one file they see. Keep all additional originals."""
    fields = contract.model_fields_set
    primary = default_original(primary_key, files)
    visible_key = primary['path'] if primary else None
    requested = contract.attachment_path or None
    replace_primary = 'attachment_path' in fields and requested != visible_key
    typed = {kind: getattr(contract, field) or None for kind, field in SLOT_FIELDS.items() if field in fields}
    before = {kind: items[0]['path'] if items else None for kind, items in files.items()}
    if replace_primary and visible_key not in typed.values():
        remove_originals(files, {visible_key})
    for kind, key in typed.items():
        previous = before[kind]
        if key == previous:
            continue
        remove_originals(files, {previous, key})
        if key:
            files[kind].insert(0, check_attachment(conn, key, kind))
        if previous and previous == primary_key:
            primary_key = key
    if replace_primary:
        primary_key = requested
        if requested and not any(item['path'] == requested for group in files.values() for item in group):
            item = check_attachment(conn, requested)
            kind = file_slot(item['filename'])
            if files[kind]:
                kind = 'legacy'
            files[kind].insert(0, item)
    return primary_key


def update_originals(conn, contract_id, contract, primary_key):
    if not contract.model_fields_set.intersection({'original_additions', 'original_removals', 'attachment_path', *SLOT_FIELDS.values()}):
        return False
    original = read_originals(conn, [contract_id])[contract_id]
    files = {kind: list(items) for kind, items in original.items()}
    new_primary = apply_single_file_fields(conn, contract, files, primary_key)
    removals = set(contract.original_removals)
    remove_originals(files, removals)
    if new_primary in removals:
        new_primary = None
    existing_keys = {item['path'] for items in files.values() for item in items}
    for kind in SLOT_FIELDS:
        for key in getattr(contract.original_additions, kind):
            if key in removals:
                raise HTTPException(status_code=400, detail='同一原件不能同时添加和移除')
            item = check_attachment(conn, key, kind)
            if key not in existing_keys:
                files[kind].append(item)
                existing_keys.add(key)
    if files == original and primary_key == new_primary:
        return False
    store_originals(conn, contract_id, files, new_primary)
    return True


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
    cursor.execute('BEGIN')
    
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
        FROM contract_ledger c
        LEFT JOIN contract_categories cc ON c.category_id = cc.id
        WHERE {where_sql}
        ORDER BY c.created_at DESC
        LIMIT ? OFFSET ?
    ''', params + [page_size, offset])
    records = cursor.fetchall()
    files = read_originals(conn, [row['id'] for row in records])
    contracts = [expose_originals(dict(row), files[row['id']]) for row in records]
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
    with closing(get_db_connection()) as conn:
        conn.execute('BEGIN')
        row = conn.execute('''
            SELECT c.*, cc.name as category_name, p.name as partner_name_full
            FROM contract_ledger c
            LEFT JOIN contract_categories cc ON c.category_id = cc.id
            LEFT JOIN partners p ON c.partner_id = p.id
            WHERE c.id = ?
        ''', (contract_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='合同不存在')
        files = read_originals(conn, [contract_id])[contract_id]
    return {'code': 200, 'data': expose_originals(dict(row), files)}

@router.post('')
async def create_contract(
    contract: ContractCreate,
    user: dict = Depends(require_permission('contract:write'))
):
    """创建合同"""
    with contract_transaction() as conn:
        if conn.execute('SELECT id FROM contracts WHERE contract_no=?', (contract.contract_no,)).fetchone():
            raise HTTPException(status_code=400, detail='合同编号已存在')
        partner_name = contract.partner_name
        if contract.partner_id:
            partner = conn.execute('SELECT name FROM partners WHERE id=?', (contract.partner_id,)).fetchone()
            if not partner:
                raise HTTPException(status_code=400, detail='所选合作方不存在')
            partner_name = partner[0]
        now = datetime.now().isoformat()
        contract_id = conn.execute("""
            INSERT INTO contracts (contract_no, name, category_id, partner_id, partner_name, amount,
                                   sign_date, expire_date, description, status, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
        """, (contract.contract_no, contract.name, contract.category_id, contract.partner_id,
              partner_name, contract.amount, contract.sign_date, contract.expire_date,
              contract.description, user['id'], now, now)).lastrowid
        update_originals(conn, contract_id, contract, None)
        description = f'新增合同: {contract.name}'
        log_contract_operation(conn, contract_id, user, '新增', description)
        write_operation(conn, user['id'], user['username'], '合同', '新增', description)
    return {'code': 200, 'message': '创建成功', 'data': {'id': contract_id}}

@router.put('/{contract_id}')
async def update_contract(
    contract_id: int,
    contract: ContractUpdate,
    user: dict = Depends(require_permission('contract:write'))
):
    """更新合同"""
    with contract_transaction() as conn:
        row = conn.execute("""SELECT f.*, stored.status AS stored_status FROM contract_ledger f
                              JOIN contracts stored ON stored.id=f.id WHERE f.id=?""", (contract_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='合同不存在')
        existing = dict(row)
        changes = contract.model_dump(exclude_unset=True, exclude={
            'attachment_path', *SLOT_FIELDS.values(), 'original_additions', 'original_removals'})
        files_changed = update_originals(conn, contract_id, contract, existing['attachment_path'])
        if 'partner_id' in changes:
            if changes['partner_id'] is not None:
                partner = conn.execute('SELECT name FROM partners WHERE id=?', (changes['partner_id'],)).fetchone()
                if not partner:
                    raise HTTPException(status_code=400, detail='所选合作方不存在')
                changes['partner_name'] = partner[0]
            elif existing['partner_id'] is not None and changes.get('partner_name') == existing['partner_name']:
                changes['partner_name'] = None
        if changes.get('status') == 'expired' and existing['stored_status'] == 'active' and existing['status'] == 'expired':
            del changes['status']
        changed = {}
        for field, value in changes.items():
            if field in ('name', 'category_id', 'status') and value is None:
                continue
            previous = existing['stored_status'] if field == 'status' else existing[field]
            if value != previous:
                changed[field] = value
        if changed or files_changed:
            changed['updated_at'] = datetime.now().isoformat()
            assignments = ', '.join(f'{field} = ?' for field in changed)
            conn.execute(f'UPDATE contracts SET {assignments} WHERE id = ?', (*changed.values(), contract_id))
            description = f'修改合同: {existing["name"]}'
            if 'name' in changed:
                description = f'合同更名：{existing["name"]} → {changed["name"]}'
            log_contract_operation(conn, contract_id, user, '修改', description)
    return {'code': 200, 'message': '更新成功'}

@router.delete('/{contract_id}')
async def delete_contract(
    contract_id: int,
    user: dict = Depends(require_permission('contract:delete'))
):
    """删除合同"""
    with contract_transaction() as conn:
        existing = stored_contract(conn, contract_id)
        description = f'删除合同: {existing["name"]}'
        log_contract_operation(conn, contract_id, user, '删除', description)
        write_operation(conn, user['id'], user['username'], '合同', '删除', description)
        legacy_tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('borrow_records', 'borrow_requests')"
        )}
        for table in ('borrow_records', 'borrow_requests'):
            if table in legacy_tables:
                conn.execute(f'DELETE FROM {table} WHERE contract_id = ?', (contract_id,))
        conn.execute('DELETE FROM contract_original_files WHERE contract_id = ?', (contract_id,))
        conn.execute('DELETE FROM contracts WHERE id = ?', (contract_id,))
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
                        key: Optional[str] = None,
                        user: dict = Depends(require_permission('contract:read'))):
    with closing(get_db_connection()) as conn:
        conn.execute('BEGIN')
        contract = stored_contract(conn, contract_id)
        files = read_originals(conn, [contract_id])[contract_id]
    if key is not None:
        groups = (files[kind],) if kind else files.values()
        original = next((item for group in groups for item in group if item['path'] == key), None)
    elif kind:
        original = files[kind][0] if files[kind] else None
    else:
        original = default_original(contract['attachment_path'], files)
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
    with contract_transaction() as conn:
        existing = stored_contract(conn, renewal.contract_id)
        old_expire = existing['expire_date']
        now = datetime.now()
        conn.execute("UPDATE contracts SET expire_date=?, status='active', updated_at=? WHERE id=?",
                     (renewal.new_expire_date, now.isoformat(), renewal.contract_id))
        conn.execute("""INSERT INTO contract_renewals
            (original_contract_id, renewal_date, old_expire_date, new_expire_date, remarks, operator_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)""", (renewal.contract_id, now.date().isoformat(), old_expire,
                renewal.new_expire_date, renewal.remarks, user['id'], now.isoformat()))
        description = f'到期日：{old_expire or "未填写"} → {renewal.new_expire_date}'
        if renewal.remarks:
            description += f'；备注：{renewal.remarks}'
        log_contract_operation(conn, renewal.contract_id, user, '续签', description, old_expire, renewal.new_expire_date)
    return {'code': 200, 'message': '续签成功'}

@router.post('/terminate')
async def terminate_contract(
    termination: ContractTermination,
    user: dict = Depends(require_permission('contract:write'))
):
    """合同终止"""
    with contract_transaction() as conn:
        stored_contract(conn, termination.contract_id)
        now = datetime.now().isoformat()
        conn.execute("UPDATE contracts SET status='terminated', updated_at=? WHERE id=?", (now, termination.contract_id))
        conn.execute("""INSERT INTO contract_terminations (contract_id, termination_date, reason, operator_id, created_at)
            VALUES (?, ?, ?, ?, ?)""", (termination.contract_id, termination.termination_date, termination.reason, user['id'], now))
        description = f'于 {termination.termination_date} 终止'
        if termination.reason:
            description += f'；原因：{termination.reason}'
        log_contract_operation(conn, termination.contract_id, user, '终止', description)
    return {'code': 200, 'message': '终止成功'}

@router.post('/{contract_id}/archive')
async def archive_contract(
    contract_id: int,
    user: dict = Depends(require_permission('contract:write'))
):
    """合同归档"""
    with contract_transaction() as conn:
        stored_contract(conn, contract_id)
        conn.execute("UPDATE contracts SET status='archived', updated_at=? WHERE id=?", (datetime.now().isoformat(), contract_id))
        log_contract_operation(conn, contract_id, user, '归档', '合同归档')
    return {'code': 200, 'message': '归档成功'}

@router.post('/export/selected', response_class=FileResponse)
def export_selected_contracts(selection: ContractExportSelection,
                              format: Literal['xlsx', 'zip', 'ledger'] = 'xlsx',
                              user: dict = Depends(require_permission('statistics:view'))):
    """导出选中合同，以及对应的嵌入原件或可解压分享文件。"""
    from ..utils.downloads import TemporaryExportResponse
    from ..utils.export import export_selected_to_excel, write_selected_workbook
    from ..utils.selected_contracts import load_selected_contracts

    contracts = load_selected_contracts(selection.ids, user, include_originals=format != 'ledger')
    day = datetime.now().strftime('%Y-%m-%d')
    filename = f'选中合同_{day}.xlsx'
    media_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    workspace = TemporaryDirectory(prefix='contract-ledger-selected-')
    try:
        directory = Path(workspace.name)
        if format == 'zip':
            from ..utils.share_bundle import write_share_bundle
            filename = f'选中合同分享包_{day}.zip'
            media_type = 'application/zip'
            output = directory / 'selected.zip'
            write_share_bundle(output, contracts)
        elif format == 'ledger':
            output = directory / 'selected.xlsx'
            export_selected_to_excel((contract.values for contract in contracts), output)
        else:
            from ..utils.embedded_originals import EmbeddedOriginal, embed_originals
            originals = []
            index_row = 2
            for contract in contracts:
                for original in contract.originals:
                    path = original.embedded_path()
                    if path is not None:
                        originals.append(EmbeddedOriginal(row=index_row, filename=original.filename, path=path))
                    index_row += 1
            base = directory / 'ledger.xlsx'
            write_selected_workbook(contracts, base)
            output = base
            if originals:
                output = directory / 'selected.xlsx'
                embed_originals(base, output, originals, column=5)
        return TemporaryExportResponse(output, workspace, media_type=media_type, headers={
            'X-Export-Filename': quote(filename, safe=''), 'Cache-Control': 'no-store'})
    except (OSError, ValueError) as exc:
        workspace.cleanup()
        raise HTTPException(422, detail=f'无法生成所选合同的导出文件：{exc}') from exc
    except BaseException:
        workspace.cleanup()
        raise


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
