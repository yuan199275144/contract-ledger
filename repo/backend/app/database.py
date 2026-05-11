"""
数据库连接配置
"""
import sqlite3
import os
from typing import Optional, List, Dict, Any
from datetime import datetime

# 数据库路径配置
DB_PATH = os.environ.get('DB_PATH', '/app/db/contract_management.db')

def get_db_path():
    """获取数据库路径"""
    if os.path.exists('/app/db'):
        return '/app/db/contract_management.db'
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'db', 'contract_management.db')

def get_db_connection():
    """获取数据库连接"""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def dict_from_row(row: sqlite3.Row) -> Dict[str, Any]:
    """将数据库行转换为字典"""
    if row is None:
        return None
    return dict(row)

def dict_list_from_rows(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    """将数据库行列表转换为字典列表"""
    return [dict_from_row(row) for row in rows]
