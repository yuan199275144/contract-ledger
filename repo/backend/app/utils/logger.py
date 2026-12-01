"""
日志工具模块
"""
from contextlib import closing
from datetime import datetime
from ..database import get_db_connection

def log_operation(user_id: int, username: str, module: str, action: str, description: str, ip_address: str = None):
    """记录操作日志"""
    with closing(get_db_connection()) as conn, conn:
        write_operation(conn, user_id, username, module, action, description, ip_address)


def write_operation(conn, user_id, username, module, action, description, ip_address=None):
    conn.execute('''
        INSERT INTO operation_logs (user_id, username, module, action, description, ip_address, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, username, module, action, description, ip_address, datetime.now().isoformat()))


def log_contract_operation(conn, contract_id, user, operation_type, operation_desc, old_value=None, new_value=None):
    """从本次业务事务中的合同读取快照；删除时在移除档案之前调用。"""
    contract = conn.execute('SELECT contract_no, name FROM contracts WHERE id=?', (contract_id,)).fetchone()
    conn.execute('INSERT OR IGNORE INTO contract_identities (id) VALUES (?)', (contract_id,))
    conn.execute('''INSERT INTO contract_logs
        (contract_id, contract_no, contract_name, operation_type, operation_desc,
         old_value, new_value, operator_id, operator_name, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (contract_id, contract['contract_no'], contract['name'], operation_type, operation_desc,
         old_value, new_value, user['id'], user.get('real_name') or user['username'], datetime.now().isoformat()))
