"""
数据库连接配置
"""
import sqlite3
import os
from contextlib import closing
from pathlib import Path
from typing import List, Dict, Any

DESKTOP_TOKEN = os.environ.get('CONTRACT_LEDGER_DESKTOP_TOKEN')
DATA_DIR = Path(os.environ.get('CONTRACT_LEDGER_DATA_DIR') or Path(__file__).resolve().parents[2] / 'db').resolve()
UPLOAD_DIR = (DATA_DIR / 'uploads' if os.environ.get('CONTRACT_LEDGER_DATA_DIR')
              else Path(__file__).resolve().parents[1] / 'uploads')
BACKUP_DIR = DATA_DIR / 'backup'

def get_db_path():
    return DATA_DIR / 'contract_management.db'

def get_db_connection():
    """获取数据库连接"""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def write_database_snapshot(path):
    with closing(get_db_connection()) as source, closing(sqlite3.connect(path)) as target:
        source.backup(target)
        if target.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('SQLite 完整性检查失败')

def dict_from_row(row: sqlite3.Row) -> Dict[str, Any]:
    """将数据库行转换为字典"""
    if row is None:
        return None
    return dict(row)

def dict_list_from_rows(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    """将数据库行列表转换为字典列表"""
    return [dict_from_row(row) for row in rows]
