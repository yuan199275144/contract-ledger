"""
日志工具模块
"""
from datetime import datetime
from ..database import get_db_connection

def log_operation(user_id: int, username: str, module: str, action: str, description: str, ip_address: str = None):
    """记录操作日志"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO operation_logs (user_id, username, module, action, description, ip_address, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, username, module, action, description, ip_address, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def log_contract_operation(contract_id: int, operation_type: str, operation_desc: str, 
                           old_value: str = None, new_value: str = None, operator_id: int = None):
    """记录合同操作流水"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO contract_logs (contract_id, operation_type, operation_desc, old_value, new_value, operator_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (contract_id, operation_type, operation_desc, old_value, new_value, operator_id, datetime.now().isoformat()))
    conn.commit()
    conn.close()
