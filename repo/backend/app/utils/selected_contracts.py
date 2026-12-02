"""读取勾选合同的一致快照，并在需要原件时检查相同的附件读取权限。"""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
import re
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from fastapi import HTTPException

from ..attachments import attachment_file, read_originals
from ..database import get_db_connection
from .auth import check_permission
from .export import selected_excel_row


@dataclass(frozen=True)
class SelectedOriginal:
    kind: str
    key: str
    filename: str

    @property
    def path(self) -> Path:
        try:
            return attachment_file(self.key)
        except FileNotFoundError as exc:
            raise HTTPException(409, detail=f'原件“{self.filename}”的文件缺失，请在合同档案中核对后导出') from exc

    @property
    def suffix(self):
        return PureWindowsPath(self.filename).suffix.lower()

    def embedded_path(self):
        if self.suffix not in ('.doc', '.docx', '.pdf'):
            return None
        path = self.path
        try:
            if self.suffix == '.docx':
                with ZipFile(path) as package:
                    with package.open('[Content_Types].xml') as types:
                        valid = any(
                            part.tag == '{http://schemas.openxmlformats.org/package/2006/content-types}Override'
                            and part.get('PartName') == '/word/document.xml'
                            and part.get('ContentType') == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'
                            for _, part in ElementTree.iterparse(types, events=('end',)))
                    valid = valid and 'word/document.xml' in package.namelist()
            else:
                with path.open('rb') as source:
                    header = source.read(12)
                valid = (header.startswith(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1') if self.suffix == '.doc'
                         else re.match(rb'^%PDF-[0-9]\.[0-9]', header) is not None)
        except (BadZipFile, KeyError, ElementTree.ParseError, RuntimeError, NotImplementedError):
            valid = False
        if not valid:
            raise HTTPException(422, detail=f'原件“{self.filename}”无法按其文件格式嵌入。请核对原件，或导出兼容分享包')
        return path


@dataclass(frozen=True)
class SelectedContract:
    id: int
    number: str
    values: tuple
    originals: tuple[SelectedOriginal, ...]


def load_selected_contracts(ids, user, *, include_originals=True) -> list[SelectedContract]:
    ids = list(dict.fromkeys(ids))
    if len(ids) > 1_048_575:
        raise HTTPException(422, detail='合同数量超过 Excel 单张工作表上限，请分批导出')
    selected = []
    count = 0
    may_read_files = check_permission(user, 'contract:read')
    with closing(get_db_connection()) as conn:
        conn.execute('BEGIN')
        for start in range(0, len(ids), 500):
            batch = ids[start:start + 500]
            placeholders = ','.join('?' for _ in batch)
            records = {row['id']: row for row in conn.execute(f"""
                SELECT id, contract_no, name, amount, expire_date, description FROM contracts
                WHERE id IN ({placeholders})""", batch)}
            if len(records) != len(batch):
                raise HTTPException(409, detail='所选合同中有记录已不存在，请刷新列表后重新选择')
            originals = read_originals(conn, batch)
            for key in batch:
                groups = originals[key]
                record = records[key]
                files = tuple(SelectedOriginal(kind, item['path'], item['filename'])
                              for kind, items in groups.items() for item in items)
                if include_originals and files and not may_read_files:
                    raise HTTPException(403, detail='没有读取合同原件的权限，可选择仅导出台账')
                count += len(files)
                if include_originals and count > 1_048_575:
                    raise HTTPException(422, detail='原件数量超过 Excel 附件表上限，请分批导出')
                try:
                    values = selected_excel_row(record, groups)
                except ValueError as exc:
                    raise HTTPException(422, detail=str(exc)) from exc
                selected.append(SelectedContract(key, record['contract_no'], values, files))
    return selected
