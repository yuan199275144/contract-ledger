"""附件存储名与用户可见文件名分开保存。"""
from pathlib import PureWindowsPath

from .database import UPLOAD_DIR


SLOT_SUFFIXES = {'electronic': ('.doc', '.docx'), 'scan': ('.pdf',)}
SLOT_FIELDS = {slot: slot + '_attachment_path' for slot in SLOT_SUFFIXES}


def file_slot(filename):
    suffix = PureWindowsPath(filename).suffix.lower()
    return next((slot for slot, suffixes in SLOT_SUFFIXES.items() if suffix in suffixes), 'legacy')


def original_files(record):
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


def default_original(record, slots):
    # Keep the original no-kind download stable when a legacy file coexists with new ones.
    return next((file for file in slots.values() if file and file['path'] == record['attachment_path']),
                slots['electronic'] or slots['scan'] or slots['legacy'])


def attachment_file(key):
    # 旧版手工保存的引用可能带有旧安装目录，恢复时只认上传目录中的文件。
    basename = PureWindowsPath(key).name
    candidate = (UPLOAD_DIR / basename).resolve()
    if not basename or candidate.parent != UPLOAD_DIR.resolve() or not candidate.is_file():
        raise FileNotFoundError(f'附件文件缺失: {basename}')
    return candidate
