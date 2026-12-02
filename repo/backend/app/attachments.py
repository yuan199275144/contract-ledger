"""附件存储名与用户可见文件名分开保存。"""
from pathlib import PureWindowsPath

from .database import UPLOAD_DIR


SLOT_SUFFIXES = {'electronic': ('.doc', '.docx'), 'scan': ('.pdf',)}
SLOT_FIELDS = {slot: slot + '_attachment_path' for slot in SLOT_SUFFIXES}
ORIGINAL_KINDS = (*SLOT_FIELDS, 'legacy')


def file_slot(filename):
    suffix = PureWindowsPath(filename).suffix.lower()
    return next((slot for slot, suffixes in SLOT_SUFFIXES.items() if suffix in suffixes), 'legacy')


def old_originals(record):
    """Classify the old single reference on read, preserving old database values."""
    slots = {'electronic': None, 'scan': None, 'legacy': None}
    for slot, field in SLOT_FIELDS.items():
        key = record[field]
        if key:
            slots[slot] = {'path': key, 'filename': record[slot + '_filename'] or PureWindowsPath(key).name}
    key = record['attachment_path']
    if key:
        file = {'path': key, 'filename': record['attachment_filename'] or PureWindowsPath(key).name}
        slot = file_slot(file['filename'])
        if slots[slot] and slots[slot]['path'] != key:
            slot = 'legacy'
        slots[slot] = file
    return slots


def prepare_original_files(conn):
    """Migrate the original single-file references once, under the schema transaction."""
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='contract_original_files'").fetchone():
        return
    conn.execute("""CREATE TABLE contract_original_files (
        contract_id INTEGER NOT NULL REFERENCES contracts(id) ON DELETE CASCADE,
        storage_key TEXT NOT NULL,
        kind TEXT NOT NULL CHECK (kind IN ('electronic', 'scan', 'legacy')),
        position INTEGER NOT NULL,
        PRIMARY KEY (contract_id, storage_key)
    )""")
    records = conn.execute("""SELECT * FROM contract_ledger_files
        WHERE COALESCE(attachment_path, '') != '' OR COALESCE(electronic_attachment_path, '') != ''
           OR COALESCE(scan_attachment_path, '') != ''""")
    conn.executemany("""INSERT INTO contract_original_files (contract_id, storage_key, kind, position)
                        VALUES (?, ?, ?, 0) ON CONFLICT(contract_id, storage_key) DO NOTHING""",
                     ((row['id'], item['path'], kind) for row in records
                      for kind, item in old_originals(row).items() if item))


def read_originals(conn, ids):
    """Read every original for the requested page, keeping each contract and kind ordered."""
    groups = {contract_id: {kind: [] for kind in ORIGINAL_KINDS} for contract_id in ids}
    for start in range(0, len(ids), 500):
        batch = ids[start:start + 500]
        placeholders = ','.join('?' for _ in batch)
        rows = conn.execute(f"""SELECT f.contract_id, f.kind, f.storage_key, a.filename
            FROM contract_original_files f LEFT JOIN attachments a ON a.storage_key = f.storage_key
            WHERE f.contract_id IN ({placeholders}) ORDER BY f.contract_id, f.kind, f.position""", batch)
        for row in rows:
            key = row['storage_key']
            groups[row['contract_id']][row['kind']].append(
                {'path': key, 'filename': row['filename'] or PureWindowsPath(key).name})
    return groups


def default_original(primary_key, files):
    first = None
    for items in files.values():
        for item in items:
            if item['path'] == primary_key:
                return item
            if first is None:
                first = item
    return first


def store_originals(conn, contract_id, files, primary_key):
    conn.execute('DELETE FROM contract_original_files WHERE contract_id=?', (contract_id,))
    conn.executemany("""INSERT INTO contract_original_files (contract_id, storage_key, kind, position)
                        VALUES (?, ?, ?, ?)""",
                     ((contract_id, item['path'], kind, position) for kind, items in files.items()
                      for position, item in enumerate(items)))
    # Keep single-file compatibility columns consistent with the ordered relation.
    conn.execute("""UPDATE contracts SET attachment_path=?, electronic_attachment_path=?,
                    scan_attachment_path=? WHERE id=?""",
                 (primary_key, files['electronic'][0]['path'] if files['electronic'] else None,
                  files['scan'][0]['path'] if files['scan'] else None, contract_id))


def attachment_file(key):
    # 旧版手工保存的引用可能带有旧安装目录，恢复时只认上传目录中的文件。
    basename = PureWindowsPath(key).name
    candidate = (UPLOAD_DIR / basename).resolve()
    if not basename or candidate.parent != UPLOAD_DIR.resolve() or not candidate.is_file():
        raise FileNotFoundError(f'附件文件缺失: {basename}')
    return candidate
