"""合同操作记录使用永久档案 ID；删除在册合同后仍可按原档案追溯。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from .database import BACKUP_DIR, write_database_snapshot


def prepare_contract_history(cursor):
    columns = {row['name'] for row in cursor.execute('PRAGMA table_info(contract_logs)')}
    upgrade = bool(columns) and 'contract_name' not in columns
    if upgrade:
        # The caller holds BEGIN IMMEDIATE. A second reader backs up the committed
        # pre-upgrade database while competing writers are excluded.
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=BACKUP_DIR) as directory:
            snapshot = Path(directory) / 'snapshot.db'
            write_database_snapshot(snapshot)
            snapshot.replace(BACKUP_DIR / f'before-contract-history-{uuid4().hex}.db')
        for table in ('contract_logs', 'contract_renewals', 'contract_terminations'):
            cursor.execute(f'ALTER TABLE {table} RENAME TO {table}_legacy')

    cursor.execute('CREATE TABLE IF NOT EXISTS contract_identities (id INTEGER PRIMARY KEY)')
    cursor.execute('''CREATE TABLE IF NOT EXISTS contract_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        contract_id INTEGER REFERENCES contract_identities(id),
        contract_no TEXT,
        contract_name TEXT,
        operation_type TEXT NOT NULL,
        operation_desc TEXT,
        old_value TEXT,
        new_value TEXT,
        operator_id INTEGER,
        operator_name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS contract_renewals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        original_contract_id INTEGER NOT NULL REFERENCES contract_identities(id),
        new_contract_id INTEGER REFERENCES contract_identities(id),
        renewal_date DATE NOT NULL, old_expire_date DATE, new_expire_date DATE,
        remarks TEXT, operator_id INTEGER REFERENCES users(id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS contract_terminations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        contract_id INTEGER NOT NULL REFERENCES contract_identities(id),
        termination_date DATE NOT NULL, reason TEXT, operator_id INTEGER REFERENCES users(id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    if upgrade:
        migrate_legacy_history(cursor)

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_contract_logs_by_contract ON contract_logs(contract_id, created_at, id)')


def migrate_legacy_history(cursor):
    cursor.execute('''INSERT INTO contract_identities (id)
        SELECT id FROM contracts UNION SELECT contract_id FROM contract_logs_legacy
        UNION SELECT original_contract_id FROM contract_renewals_legacy
        UNION SELECT new_contract_id FROM contract_renewals_legacy WHERE new_contract_id IS NOT NULL
        UNION SELECT contract_id FROM contract_terminations_legacy''')
    # The previous version wrote the pre-edit name in its edit description.
    # The next such edit reveals the name in effect after this event.
    cursor.execute('''WITH history AS (
        SELECT l.*, MIN(CASE WHEN operation_type='修改' AND operation_desc LIKE '修改合同: %' THEN id END)
            OVER (PARTITION BY contract_id ORDER BY id ROWS BETWEEN 1 FOLLOWING AND UNBOUNDED FOLLOWING) AS next_edit
        FROM contract_logs_legacy l
    )
    INSERT INTO contract_logs (id, contract_id, contract_no, contract_name, operation_type,
        operation_desc, old_value, new_value, operator_id, operator_name, created_at)
    SELECT h.id, h.contract_id, c.contract_no,
        CASE WHEN h.operation_type='新增' AND h.operation_desc LIKE '新增合同: %'
             THEN substr(h.operation_desc, length('新增合同: ')+1)
             ELSE coalesce(substr(e.operation_desc, length('修改合同: ')+1), c.name) END,
        h.operation_type, h.operation_desc, h.old_value, h.new_value, h.operator_id,
        coalesce(nullif(u.real_name,''), u.username), h.created_at
    FROM history h LEFT JOIN contract_logs_legacy e ON e.id=h.next_edit
    LEFT JOIN contracts c ON c.id=h.contract_id LEFT JOIN users u ON u.id=h.operator_id''')
    # Old delete events have no archive ID or contract number. A name match
    # would incorrectly associate namesakes or a later reuse of a number.
    cursor.execute('''INSERT INTO contract_logs (contract_name, operation_type, operation_desc,
        operator_id, operator_name, created_at)
        SELECT CASE WHEN description LIKE '删除合同: %' THEN substr(description,length('删除合同: ')+1) END,
               action, description, user_id, username, created_at
        FROM operation_logs WHERE module='合同' AND action='删除' ORDER BY id''')
    for table, columns in (
        ('contract_renewals', 'id, original_contract_id, new_contract_id, renewal_date, old_expire_date, new_expire_date, remarks, operator_id, created_at'),
        ('contract_terminations', 'id, contract_id, termination_date, reason, operator_id, created_at')
    ):
        cursor.execute(f'INSERT INTO {table} ({columns}) SELECT {columns} FROM {table}_legacy')
    for table in ('contract_logs', 'contract_renewals', 'contract_terminations'):
        cursor.execute(f'DROP TABLE {table}_legacy')
