"""Portable workbook and its original files, with links relative to the workbook."""
import re
from pathlib import PureWindowsPath
from zipfile import ZIP_DEFLATED, ZipFile

from .export import write_selected_workbook


def share_name(text, length):
    # Windows paths and Excel link fragments have different special characters.
    safe = re.sub(r'[<>:"/\\|?*#%\[\]\x00-\x1f]', '_', text)
    return safe[:length].strip(' .') or '未命名'


def write_share_bundle(destination, contracts):
    targets = {}
    row = 2
    workbook = destination.parent / '合同台账.xlsx'
    with ZipFile(destination, 'w', compression=ZIP_DEFLATED, compresslevel=1) as archive:
        for index, contract in enumerate(contracts, 1):
            folder = f'合同原件/{index:04d}-{share_name(contract.values[0], 36)}'
            for position, original in enumerate(contract.originals, 1):
                name = PureWindowsPath(original.filename)
                suffix = name.suffix.lower()
                # Other historical formats still travel as data, without a launchable link.
                viewable = suffix in {'.doc', '.docx', '.pdf', '.xls', '.xlsx', '.txt',
                                      '.csv', '.png', '.jpg', '.jpeg', '.tif', '.tiff'}
                leaf = share_name(name.stem, 68) + (suffix if viewable else '.bin')
                target = f'{folder}/{position:03d}-{leaf}'
                archive.write(original.path, target)
                if viewable:
                    targets[row] = target
                row += 1
        write_selected_workbook(contracts, workbook, archive_targets=targets)
        archive.write(workbook, workbook.name)
