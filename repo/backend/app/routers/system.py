"""
系统设置路由模块
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import FileResponse
from typing import Optional
from datetime import datetime
import sqlite3
import zipfile
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from ..attachments import attachment_file
from ..models.schemas import SystemSettingUpdate
from ..database import BACKUP_DIR, DESKTOP_TOKEN, UPLOAD_DIR, get_db_connection, get_db_path, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation

router = APIRouter(prefix='/api/system', tags=['系统设置'])

@router.get('/settings')
async def get_system_settings(user: dict = Depends(get_current_user)):
    """获取系统设置"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT setting_key, setting_value, description FROM system_settings WHERE setting_key != 'max_borrow_days'")
    settings = dict_list_from_rows(cursor.fetchall())
    conn.close()
    
    # 转换为字典格式
    settings_dict = {s['setting_key']: s['setting_value'] for s in settings}
    if DESKTOP_TOKEN:
        settings_dict.update(backup_path=str(BACKUP_DIR), upload_path=str(UPLOAD_DIR))
    
    return {'code': 200, 'data': settings_dict}

@router.put('/settings')
async def update_system_setting(
    setting: SystemSettingUpdate,
    user: dict = Depends(require_permission('settings:manage'))
):
    """更新系统设置"""
    if DESKTOP_TOKEN and setting.setting_key in ('backup_path', 'upload_path'):
        raise HTTPException(status_code=400, detail='桌面数据目录由启动程序指定')
    if setting.setting_key == 'max_borrow_days':
        raise HTTPException(status_code=404, detail='设置项不存在')
    if setting.setting_key == 'warning_days':
        try:
            days = int(setting.setting_value)
        except ValueError:
            days = 0
        if not 1 <= days <= 365:
            raise HTTPException(status_code=400, detail='天数需为 1 至 365 的整数')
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

def backup_source():
    source_file = get_db_path()
    if not source_file.is_file():
        raise HTTPException(status_code=404, detail='数据库文件不存在')
    return source_file


def write_verified_backup(source_file, directory):
    """从同一数据库快照提取备份数据与附件清单，全部校验后才交给调用方。"""
    snapshot = directory / source_file.name
    with closing(get_db_connection()) as source, closing(sqlite3.connect(snapshot)) as target:
        source.backup(target)
        if target.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('SQLite 完整性检查失败')
        keys = target.execute("""SELECT storage_key FROM attachments UNION
            SELECT attachment_path FROM contracts WHERE COALESCE(attachment_path, '') != '' UNION
            SELECT electronic_attachment_path FROM contracts WHERE COALESCE(electronic_attachment_path, '') != '' UNION
            SELECT scan_attachment_path FROM contracts WHERE COALESCE(scan_attachment_path, '') != ''""").fetchall()
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    archive = directory / f'contract_management_{stamp}_{uuid4().hex[:8]}.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as bundle:
        bundle.write(snapshot, source_file.name)
        files = {attachment_file(key) for key, in keys}
        for path in sorted(files):
            bundle.write(path, f'uploads/{path.name}')
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() is not None:
            raise ValueError('备份 ZIP 完整性检查失败')
    snapshot.unlink()
    return archive


@contextmanager
def backup_errors():
    try:
        yield
    except (OSError, ValueError, sqlite3.Error, zipfile.BadZipFile) as exc:
        raise HTTPException(status_code=500, detail=f'备份失败: {exc}') from exc


@router.post('/backup')
def backup_database(user: dict = Depends(require_permission('settings:manage'))):
    source_file = backup_source()
    backup_dir = BACKUP_DIR
    with backup_errors():
        if not DESKTOP_TOKEN:
            with closing(get_db_connection()) as conn:
                row = conn.execute("SELECT setting_value FROM system_settings WHERE setting_key='backup_path'").fetchone()
                if row and row[0]:
                    backup_dir = Path(row[0])
        backup_dir.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=backup_dir) as work:
            archive = write_verified_backup(source_file, Path(work))
            backup_file = archive.replace(backup_dir / archive.name)
    log_operation(user['id'], user['username'], '系统设置', '备份', f'数据备份: {backup_file}')
    return {'code': 200, 'message': '备份成功', 'data': {'backup_file': str(backup_file)}}


class BackupExportResponse(FileResponse):
    def __init__(self, archive, workspace):
        super().__init__(archive, media_type='application/zip', stat_result=archive.stat(),
                         headers={'X-Backup-Filename': archive.name, 'Cache-Control': 'no-store'})
        self.workspace = workspace

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            # Also release the validated archive if the client disconnects while streaming.
            self.workspace.cleanup()


@router.post('/backup/export', response_class=FileResponse)
def export_backup(user: dict = Depends(require_permission('settings:manage'))):
    source_file = backup_source()
    with backup_errors():
        workspace = TemporaryDirectory(prefix='contract-ledger-export-')
        try:
            archive = write_verified_backup(source_file, Path(workspace.name))
            response = BackupExportResponse(archive, workspace)
            log_operation(user['id'], user['username'], '系统设置', '导出', f'导出台账备份: {archive.name}')
            return response
        except BaseException:
            workspace.cleanup()
            raise

@router.get('/info')
async def get_system_info(request: Request, user: dict = Depends(get_current_user)):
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
            'version': request.app.version
        }
    }
