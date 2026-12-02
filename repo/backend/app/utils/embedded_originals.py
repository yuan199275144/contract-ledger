"""Embed original files in an Excel worksheet as independently openable OLE Package objects."""
import base64
from dataclasses import dataclass
import os
from pathlib import Path, PureWindowsPath
import shutil
import struct
from tempfile import TemporaryDirectory
from uuid import UUID
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile


@dataclass(frozen=True)
class EmbeddedOriginal:
    row: int
    filename: str
    path: Path


_SECTOR = 512
_END, _FREE, _FAT, _DIFAT = 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD, 0xFFFFFFFC
_PACKAGE = UUID('0003000c-0000-0000-c000-000000000046').bytes_le
_RELS = 'http://schemas.openxmlformats.org/package/2006/relationships'
_OFFICE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
_TYPES = 'http://schemas.openxmlformats.org/package/2006/content-types'
_SHEET = 'xl/worksheets/sheet2.xml'
_SHEET_RELS = 'xl/worksheets/_rels/sheet2.xml.rels'
# Original, transparent document/open icon; shared by every attachment.
_ICON = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAADAAAAAsCAYAAAAjFjtnAAABhElEQVR42mP8//8/w1AGLLgkMuZ0DSqfzUgpY8QmzogeAzCH10ek'
    'DaqQblwxC6tHUDyQMafr/2BzODaPIHuCaSg5HpYykJM3E8MQB0xDKfSxxQILqZqdCpPJtnhf/1zaxAC9ACWeJ7keIAQuz15Dknrd'
    '1BC4J6gZEwOSiakZEwNWClHLE3T3AHLSo4YnBiQGqOkJuntANzUEnqGp4YkhXxOzDESywVa8jtgYGPXAkM8DhfO6iFLXn1Q2'
    'GgM0iQFyQlatNArBEWBjYGBgYLBuzGQ4Wj998McAiuPRgHVj5uCtB/A5HJsniI0NmmViQknrXvdyBqXSyKGRiXGF/r3u5RQn'
    'J5pnYkJJB+YJbLFBTMYeNMUovtgYMvXAve7lJHuEZTB5gJxMzTSUHT8oYoDSopTmMXCrexnZjiemMmOhpG9LLGBnYGD4CW3z'
    'UNPxI7M1SumwIKEaltQWKd1jAJ8DyWlOw6eYhtIcAfI00/Dp1M9IKWOEzQQOpUm+4TXNOiwmuocaAABEOqOzNV+GFgAAAABJRU5ErkJggg==')


def _ceil_div(value, unit):
    return (value + unit - 1) // unit


def _words(values):
    return struct.pack(f'<{len(values)}I', *values)


def _directory_entry(name, kind, child, class_id, first, size):
    encoded = (name + '\0').encode('utf-16le')
    return encoded.ljust(64, b'\0') + struct.pack(
        '<HBBIII16sIQQIQ', len(encoded), kind, 1, _FREE, _FREE, child, class_id, 0, 0, 0, first, size)


def _package(output, original):
    """Write one CFB v3 stream, using the mini-stream for native payloads below 4096 bytes."""
    name = original.filename
    leaf = PureWindowsPath(name)
    if not name or name != leaf.name or leaf.is_reserved() or name.endswith(('.', ' ')) or any(
            ord(ch) < 32 or ch in '<>:"/\\|?*' for ch in name):
        raise ValueError('原件名称无法作为独立文件打开')
    # Windows Packager consumes three legacy ANSI names and their optional UTF-16 counterparts.
    # Use only a leaf name: there is no external source path, command or machine-specific location.
    ansi = name.encode('gbk', 'replace').replace(b'?', b'_') + b'\0'
    wide = name.encode('utf-16le')
    suffix = (_words([len(wide) // 2]) + wide) * 3
    with original.path.open('rb') as source:
        file_size = os.fstat(source.fileno()).st_size
        prefix = b'\x02\0' + ansi + ansi + struct.pack('<HHI', 0, 3, len(ansi)) + ansi
        native_size = 4 + len(prefix) + 4 + file_size + len(suffix)
        if native_size > 0x7FFFFFFF:
            raise ValueError(f'原件超出 OLE Package 大小上限：{name}')
        prefix = _words([native_size - 4]) + prefix + _words([file_size])
        mini = native_size < 4096
        data_count = _ceil_div(native_size, _SECTOR)
        data_end = data_count - 1
        directory = data_count
        mini_fat = directory + 1 if mini else _END
        data_sectors = data_count + 1 + int(mini)
        fats = difats = 0
        while True:
            needed = _ceil_div(data_sectors + fats + difats, 128)
            extra = _ceil_div(max(0, needed - 109), 127)
            if (fats, difats) == (needed, extra):
                break
            fats, difats = needed, extra
        first_fat = data_sectors + difats
        if (1 + first_fat + fats) * _SECTOR > 2**31:
            raise ValueError(f'原件超出 OLE Package 大小上限：{name}')
        header = (bytes.fromhex('D0CF11E0A1B11AE1') + bytes(16)
                  + struct.pack('<5H', 0x3E, 3, 0xFFFE, 9, 6) + bytes(6)
                  + _words([0, fats, directory, 0, 4096, mini_fat, int(mini), data_sectors if difats else _END, difats]))
        header_fats = list(range(first_fat, first_fat + min(fats, 109)))
        output.write(header + _words(header_fats + [_FREE] * (109 - len(header_fats))))
        output.write(prefix)
        remaining = file_size
        while remaining:
            chunk = source.read(min(remaining, 1024 * 1024))
            if not chunk:
                raise OSError(f'读取原件时大小已改变：{name}')
            output.write(chunk)
            remaining -= len(chunk)
        if source.read(1):
            raise OSError(f'读取原件时大小已改变：{name}')
        output.write(suffix + bytes(data_count * _SECTOR - native_size))
    mini_count = _ceil_div(native_size, 64) if mini else 0
    output.write(_directory_entry('Root Entry', 5, 1, _PACKAGE, 0 if mini else _END, mini_count * 64)
                 + _directory_entry('\x01Ole10Native', 2, _FREE, bytes(16), 0, native_size) + bytes(256))
    if mini:
        output.write(_words(list(range(1, mini_count)) + [_END] + [_FREE] * (128 - mini_count)))
    for i in range(difats):
        start = first_fat + 109 + i * 127
        batch = list(range(start, min(start + 127, first_fat + fats)))
        following = data_sectors + i + 1 if i + 1 < difats else _END
        output.write(_words(batch + [_FREE] * (127 - len(batch)) + [following]))
    for block in range(fats):
        entries = []
        for sector in range(block * 128, (block + 1) * 128):
            if sector < data_end:
                entries.append(sector + 1)
            elif sector < data_sectors:
                entries.append(_END)
            elif sector < first_fat:
                entries.append(_DIFAT)
            elif sector < first_fat + fats:
                entries.append(_FAT)
            else:
                entries.append(_FREE)
        output.write(_words(entries))


def _relationship(root, rid, kind, target):
    ET.SubElement(root, f'{{{_RELS}}}Relationship', Id=rid, Type=_OFFICE + '/' + kind, Target=target)


def _xml(root):
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def _vml(originals, column):
    idmap = ','.join(str(cluster) for cluster in range(2, (2048 + len(originals)) // 1024 + 1))
    shapes = ['<xml xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" '
              'xmlns:x="urn:schemas-microsoft-com:office:excel"><o:shapelayout v:ext="edit">'
              f'<o:idmap v:ext="edit" data="{idmap}"/></o:shapelayout>'
              '<v:shapetype id="_x0000_t75" coordsize="21600,21600" o:spt="75" o:preferrelative="t" '
              'path="m,l21600,0,21600,21600,0,21600xe" filled="f" stroked="f"><v:path o:connecttype="rect"/>'
              '<o:lock v:ext="edit" aspectratio="t"/></v:shapetype>']
    col = column - 1
    for index, item in enumerate(originals, 1):
        row = item.row - 1
        shapes.append(f'<v:shape id="_x0000_s{2048 + index}" type="#_x0000_t75" '
                      f'style="position:absolute;width:36pt;height:33pt;z-index:{index}" o:ole="">'
                      '<v:imagedata o:relid="rIdIcon" o:title=""/>'
                      f'<x:ClientData ObjectType="Pict"><x:MoveWithCells/><x:Anchor>{col}, 5, {row}, 4, '
                      f'{col}, 53, {row}, 48</x:Anchor><x:CF>Pict</x:CF></x:ClientData></v:shape>')
    return ''.join(shapes) + '</xml>'


def embed_originals(workbook: Path, destination: Path, originals: list[EmbeddedOriginal], *, column: int = 5) -> None:
    """Add one native Package in each designated row of the app-generated second worksheet."""
    if not 1 <= column <= 16384 or any(not 1 <= f.row <= 1048576 for f in originals):
        raise ValueError('原件索引位置超出 Excel 工作表范围')
    if len({f.row for f in originals}) != len(originals):
        raise ValueError('原件索引行重复')
    with TemporaryDirectory(dir=destination.parent) as scratch:
        result = Path(scratch) / 'embedded.xlsx'
        if originals:
            _write_workbook(workbook, result, originals, column)
        else:
            shutil.copyfile(workbook, result)
        result.replace(destination)


def _write_workbook(workbook, destination, originals, column):
    with ZipFile(workbook) as src, ZipFile(destination, 'w', ZIP_DEFLATED) as output:
        sheet = src.read(_SHEET)
        end = sheet.rfind(b'</worksheet>')
        if end < 0 or b'<legacyDrawing' in sheet or b'<oleObjects' in sheet:
            raise ValueError('原件索引工作表结构异常')
        types = ET.fromstring(src.read('[Content_Types].xml'))
        existing = {node.get('Extension') for node in types}
        for ext, mime in [('png', 'image/png'), ('vml', 'application/vnd.openxmlformats-officedocument.vmlDrawing')]:
            if ext not in existing:
                ET.SubElement(types, f'{{{_TYPES}}}Default', Extension=ext, ContentType=mime)
        rels = (ET.fromstring(src.read(_SHEET_RELS)) if _SHEET_RELS in src.namelist()
                else ET.Element(f'{{{_RELS}}}Relationships'))
        _relationship(rels, 'rIdOriginalDrawing', 'vmlDrawing', '../drawings/originals.vml')
        objects = [f'<legacyDrawing xmlns:r="{_OFFICE}" r:id="rIdOriginalDrawing"/><oleObjects xmlns:r="{_OFFICE}">']
        for index, item in enumerate(originals, 1):
            rid = f'rIdOriginal{index}'
            part = f'xl/embeddings/oleObject{index}.bin'
            _relationship(rels, rid, 'oleObject', f'../embeddings/oleObject{index}.bin')
            objects.append(f'<oleObject progId="Package" shapeId="{2048 + index}" r:id="{rid}"/>')
            ET.SubElement(types, f'{{{_TYPES}}}Override', PartName='/' + part,
                          ContentType='application/vnd.openxmlformats-officedocument.oleObject')
            with output.open(part, 'w', force_zip64=True) as target:
                _package(target, item)
        objects.append('</oleObjects>')
        for entry in src.infolist():
            if entry.filename not in (_SHEET, _SHEET_RELS, '[Content_Types].xml'):
                with src.open(entry) as read, output.open(entry, 'w') as write:
                    shutil.copyfileobj(read, write, 1024 * 1024)
        output.writestr(_SHEET, sheet[:end] + ''.join(objects).encode() + sheet[end:])
        output.writestr(_SHEET_RELS, _xml(rels))
        output.writestr('xl/drawings/originals.vml', _vml(originals, column))
        images = ET.Element(f'{{{_RELS}}}Relationships')
        _relationship(images, 'rIdIcon', 'image', '../media/original-icon.png')
        output.writestr('xl/drawings/_rels/originals.vml.rels', _xml(images))
        output.writestr('xl/media/original-icon.png', _ICON)
        output.writestr('[Content_Types].xml', _xml(types))
